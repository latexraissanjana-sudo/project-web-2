import { useState } from 'react';
import { CheckCircle2, Loader2, Play, XCircle } from 'lucide-react';
import { runTestSuite } from '../api';
import type { TestSuiteResponse } from '../types';

export function VerificationView() {
  const [suite, setSuite] = useState<TestSuiteResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleRun() {
    setLoading(true);
    setError(null);
    try {
      const res = await runTestSuite();
      setSuite(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to execute verification suite.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Verification Suite</h1>
          <p className="text-sm text-ink-secondary mt-1 max-w-2xl">
            Execute the five unit, integration, and Shapley property tests defined in Chapter 6 (Table 6.1) directly
            against the live Python engine.
          </p>
        </div>

        <button
          onClick={() => void handleRun()}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium text-white bg-accent rounded-lg hover:bg-accent-hover disabled:opacity-60 cursor-pointer whitespace-nowrap shrink-0 self-start"
        >
          {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
          {loading ? 'Running checks...' : suite ? 'Re-run Test Suite' : 'Run Verification Tests'}
        </button>
      </div>

      {error && (
        <div className="p-3.5 text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-lg">
          {error}
        </div>
      )}

      {suite && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-secondary">
          <span className="font-medium text-ink">
            {suite.passed} of {suite.total} checks passed
          </span>
          <span aria-hidden="true">·</span>
          <span>Model: {suite.model_name}</span>
          <span aria-hidden="true">·</span>
          <span className="font-mono tabular-nums">
            Ran at {new Date(suite.ran_at).toLocaleTimeString()}
          </span>
        </div>
      )}

      <div className="bg-surface border border-line rounded-lg overflow-hidden">
        {!suite && !loading ? (
          <div className="p-12 text-center space-y-3">
            <div className="text-sm font-medium text-ink">Ready to verify pipeline invariants</div>
            <p className="text-xs text-ink-muted max-w-md mx-auto">
              Tests verify stratified test fraud rate, exact Shapley additivity (base + sum equals model log-odds),
              repeatability, high-risk alert scoring, and rejection of incomplete 5-feature payloads.
            </p>
            <button
              onClick={() => void handleRun()}
              className="px-4 py-2 text-xs font-medium text-white bg-accent rounded-lg hover:bg-accent-hover cursor-pointer"
            >
              Run Verification Tests
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50/70 text-ink-muted border-b border-line">
                  <th className="py-2.5 px-4 text-left font-medium w-10">#</th>
                  <th className="py-2.5 px-3 text-left font-medium">Test Description</th>
                  <th className="py-2.5 px-3 text-left font-medium">Expected Result</th>
                  <th className="py-2.5 px-3 text-left font-medium">Live Engine Result</th>
                  <th className="py-2.5 px-3 text-left font-medium">Report Ref.</th>
                  <th className="py-2.5 px-4 text-right font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading && !suite
                  ? Array.from({ length: 5 }).map((_, i) => (
                      <tr key={i} className="animate-pulse">
                        <td colSpan={6} className="py-3.5 px-4">
                          <div className="h-3.5 bg-slate-100 rounded w-full" />
                        </td>
                      </tr>
                    ))
                  : suite?.tests.map((t) => (
                      <tr key={t.id} className="hover:bg-slate-50/60">
                        <td className="py-3 px-4 font-mono text-ink-muted">{t.id}</td>
                        <td className="py-3 px-3 font-medium text-ink">{t.name}</td>
                        <td className="py-3 px-3 text-ink-secondary">{t.expected}</td>
                        <td className="py-3 px-3 font-mono text-ink">{t.actual}</td>
                        <td className="py-3 px-3 font-mono text-ink-muted whitespace-nowrap">
                          {t.report_actual}
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          {t.status === 'pass' ? (
                            <span className="inline-flex items-center gap-1 text-[#15803d] font-medium">
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Pass
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-[#b42318] font-medium">
                              <XCircle className="h-3.5 w-3.5" />
                              Fail
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <section className="bg-surface border border-line rounded-lg p-5 space-y-2">
        <h2 className="text-sm font-semibold text-ink">Validation Strategy & Limitations</h2>
        <p className="text-xs text-ink-secondary leading-relaxed max-w-3xl">
          Data is split into separate training (22,400), validation (5,600), and test (12,000) sets with stratification
          preserving the fraud rate across splits. Decision thresholds and the winning model are chosen on validation
          only. Exact Shapley additivity holds by construction over all 256 subsets, so passing checks verifies
          mathematical implementation faithfulness rather than predictive accuracy or human usefulness.
        </p>
      </section>
    </div>
  );
}
