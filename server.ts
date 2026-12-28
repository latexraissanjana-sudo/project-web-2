import express, { Request, Response } from 'express';
import { spawn, ChildProcess } from 'child_process';
import fs from 'fs';
import http from 'http';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT || 3000);
const PYTHON_PORT = Number(process.env.PYTHON_PORT || 5001);
const PYTHON_HOST = '127.0.0.1';

const ALLOWED_GET_PATHS = new Set([
  '/health',
  '/overview',
  '/threshold',
  '/transactions',
  '/sample-cases',
  '/decisions',
]);

const ALLOWED_POST_PATHS = new Set([
  '/score',
  '/run-tests',
  '/decisions',
]);

let pythonProcess: ChildProcess | null = null;
let isShuttingDown = false;
let pythonReady = false;

function startPythonBackend(): void {
  const backendDir = path.resolve(__dirname, 'backend');
  const scriptPath = path.resolve(backendDir, 'api_server.py');

  pythonProcess = spawn('python3', [scriptPath], {
    cwd: backendDir,
    env: {
      ...process.env,
      PYTHON_PORT: String(PYTHON_PORT),
      PYTHONUNBUFFERED: '1',
    },
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  pythonProcess.stdout?.on('data', (chunk: Buffer) => {
    const text = chunk.toString().trim();
    if (text) {
      console.log(`[ml-backend] ${text}`);
      if (text.includes('FraudEngine ready')) {
        pythonReady = true;
      }
    }
  });

  pythonProcess.stderr?.on('data', (chunk: Buffer) => {
    const text = chunk.toString().trim();
    if (text) {
      console.error(`[ml-backend] ${text}`);
    }
  });

  pythonProcess.on('exit', (code, signal) => {
    pythonReady = false;
    pythonProcess = null;
    if (!isShuttingDown) {
      console.error(`[ml-backend] exited unexpectedly (code=${code}, signal=${signal}). Restarting in 2s...`);
      setTimeout(startPythonBackend, 2000);
    }
  });
}

function proxyToPython(req: Request, res: Response, subpath: string): void {
  const queryStart = req.originalUrl.indexOf('?');
  const queryString = queryStart >= 0 ? req.originalUrl.slice(queryStart) : '';
  const targetPath = `${subpath}${queryString}`;

  const bodyData =
    req.method === 'POST' && req.body !== undefined
      ? Buffer.from(JSON.stringify(req.body), 'utf8')
      : undefined;

  const headers: http.OutgoingHttpHeaders = {
    Accept: 'application/json',
  };
  if (bodyData) {
    headers['Content-Type'] = 'application/json';
    headers['Content-Length'] = bodyData.length;
  }

  const proxyReq = http.request(
    {
      hostname: PYTHON_HOST,
      port: PYTHON_PORT,
      path: targetPath,
      method: req.method,
      headers,
      timeout: 15000,
    },
    (proxyRes) => {
      const chunks: Buffer[] = [];
      proxyRes.on('data', (chunk: Buffer) => chunks.push(chunk));
      proxyRes.on('end', () => {
        const raw = Buffer.concat(chunks);
        const status = proxyRes.statusCode || 502;
        if (subpath === '/health' && status === 200) {
          pythonReady = true;
        }
        res.status(status);
        res.setHeader('Content-Type', 'application/json; charset=utf-8');
        res.setHeader('Cache-Control', 'no-store');
        res.send(raw);
      });
    },
  );

  proxyReq.on('timeout', () => {
    proxyReq.destroy();
    if (!res.headersSent) {
      res.status(504).json({ error: 'ML backend request timed out.' });
    }
  });

  proxyReq.on('error', () => {
    if (!res.headersSent) {
      if (subpath === '/health') {
        res.status(503).json({
          status: 'initializing',
          ready: false,
          message: 'Training models on 40,000 synthetic transactions...',
        });
        return;
      }
      res.status(503).json({
        error: 'ML backend is initializing. Please retry in a moment.',
        initializing: true,
      });
    }
  });

  if (bodyData) {
    proxyReq.write(bodyData);
  }
  proxyReq.end();
}

async function createServer(): Promise<void> {
  startPythonBackend();

  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '64kb' }));

  // Basic security headers compatible with iframe preview
  app.use((_req, res, next) => {
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
    next();
  });

  // Strict allowlisted REST gateway proxy to 127.0.0.1:5001
  app.get('/api/*', (req, res) => {
    const subpath = req.path.replace(/^\/api/, '');
    if (!ALLOWED_GET_PATHS.has(subpath)) {
      res.status(404).json({ error: 'Unknown API endpoint' });
      return;
    }
    if (!pythonReady && subpath !== '/health') {
      // Allow /health to probe readiness, give others a direct proxy attempt
    }
    proxyToPython(req, res, subpath);
  });

  app.post('/api/*', (req, res) => {
    const subpath = req.path.replace(/^\/api/, '');
    if (!ALLOWED_POST_PATHS.has(subpath)) {
      res.status(404).json({ error: 'Unknown API endpoint' });
      return;
    }
    proxyToPython(req, res, subpath);
  });

  // Serve built assets in production or Vite middleware in development
  const isProd = process.env.NODE_ENV === 'production';
  if (isProd) {
    const distDir = path.resolve(__dirname, 'dist');
    const publicAssets = path.resolve(__dirname, 'public');
    if (fs.existsSync(publicAssets)) {
      app.use(express.static(publicAssets));
    }
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.resolve(distDir, 'index.html'));
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  const server = app.listen(PORT, '0.0.0.0', () => {
    console.log(`Express gateway listening on http://0.0.0.0:${PORT}`);
  });

  const shutdown = () => {
    if (isShuttingDown) return;
    isShuttingDown = true;
    if (pythonProcess) {
      pythonProcess.kill('SIGTERM');
    }
    server.close(() => process.exit(0));
    setTimeout(() => process.exit(0), 2000).unref();
  };

  process.on('SIGINT', shutdown);
  process.on('SIGTERM', shutdown);
}

createServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
