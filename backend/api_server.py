"""ThreadingHTTPServer REST backend for the XAI Fraud Detection workbench."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from fraud_engine import FraudEngine

ENGINE: FraudEngine | None = None


class FraudAPIHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy per-request logs in production stdout
        return

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError:
            raise ValueError("Invalid Content-Length header")
        if length < 0 or length > 65536:
            raise ValueError("Request payload too large")
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        assert ENGINE is not None
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/health":
                self._send_json(200, {
                    "status": "ok",
                    "selected_model": ENGINE.selected_model,
                    "startup_seconds": ENGINE.startup_seconds,
                })
                return

            if path == "/overview":
                self._send_json(200, ENGINE.get_overview())
                return

            if path == "/threshold":
                model_id = qs.get("modelId", [None])[0]
                raw_t = qs.get("threshold", [str(ENGINE.thresholds[ENGINE.selected_model])])[0]
                try:
                    threshold = float(raw_t)
                except ValueError:
                    self._send_json(400, {"error": "threshold must be a valid number"})
                    return
                self._send_json(200, ENGINE.get_threshold_metrics(model_id, threshold))
                return

            if path == "/transactions":
                model_id = qs.get("modelId", [None])[0]
                filter_mode = qs.get("filter", ["all"])[0]
                search = qs.get("search", [""])[0]
                try:
                    limit = int(qs.get("limit", ["40"])[0])
                    offset = int(qs.get("offset", ["0"])[0])
                except ValueError:
                    self._send_json(400, {"error": "limit and offset must be integers"})
                    return
                self._send_json(
                    200,
                    ENGINE.list_transactions(model_id, filter_mode, search, limit, offset),
                )
                return

            if path == "/sample-cases":
                self._send_json(200, {"cases": ENGINE.sample_cases})
                return

            if path == "/decisions":
                self._send_json(200, ENGINE.list_decisions())
                return

            self._send_json(404, {"error": "Not found"})
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": f"Server error: {type(exc).__name__}"})

    def do_POST(self) -> None:
        assert ENGINE is not None
        path = urlparse(self.path).path

        try:
            if path == "/score":
                body = self._read_json_body()
                features = body.get("features")
                if features is None:
                    features = {k: v for k, v in body.items() if k != "modelId"}
                result = ENGINE.score_transaction(features, model_id=body.get("modelId"))
                self._send_json(200, result)
                return

            if path == "/run-tests":
                self._send_json(200, ENGINE.run_test_suite())
                return

            if path == "/decisions":
                body = self._read_json_body()
                record = ENGINE.record_decision(body)
                self._send_json(201, record)
                return

            self._send_json(404, {"error": "Not found"})
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": f"Server error: {type(exc).__name__}"})


def main() -> None:
    global ENGINE
    port = int(os.environ.get("PYTHON_PORT", "5001"))
    print("Training fraud detection models (40,000 synthetic transactions)...", flush=True)
    ENGINE = FraudEngine(n_rows=40000, seed=42)
    print(
        f"FraudEngine ready in {ENGINE.startup_seconds}s | selected={ENGINE.selected_model} "
        f"| listening on http://127.0.0.1:{port}",
        flush=True,
    )
    server = ThreadingHTTPServer(("127.0.0.1", port), FraudAPIHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
