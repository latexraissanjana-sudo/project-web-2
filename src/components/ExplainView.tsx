import { useEffect, useState } from 'react';
import { Check, Loader2, Play, RotateCcw } from 'lucide-react';
import { recordDecision, scoreTransaction } from '../api';
import type {
  DecisionKind,
  FeatureMeta,
  ModelId,
  OverviewResponse,
  SampleCase,
  ScoreResponse,
  TransactionFeatures,
} from '../types';
import { ShapWaterfallChart } from './Charts';

interface ExplainViewProps {
  overview: OverviewResponse;
  activeModelId: ModelId;
  onSelectModel: (id: ModelId) => void;
  sampleCases: SampleCase[];
  initialTransaction: { txn_id: string; features: TransactionFeatures } | null;
  onDecisionSaved: () => void;
}

const DEFAULT_FIG_7_3: TransactionFeatures = {
  amount: 11768.93,
  hour: 1,
  dist_home_km: 113.22,
  txn_last_24h: 4,
  amt_to_avg: 3.2,
  new_device: 0,
  foreign: 1,
  account_age_days: 173,
};

export function ExplainView({
  overview,
  activeModelId,
  onSelectModel,
  sampleCases,
  initialTransaction,
  onDecisionSaved,
}: ExplainViewProps) {
  const [txnId, setTxnId] = useState<string>(initialTransaction?.txn_id ?? 'RPT-0703');
  const [features, setFeatures] = useState<TransactionFeatures>(
    initialTransaction?.features ?? sampleCases[0]?.features ?? DEFAULT_FIG_7_3,
  );
  const [result, setResult] = useState<ScoreResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [decision, setDecision] = useState<DecisionKind>('confirm_fraud');
  const [note, setNote] = useState('');
  const [savingDecision, setSavingDecision] = useState(false);
  const [savedId, setSavedId] = useState<string | null>(null);

  // Run scoring whenever transaction passed from another view changes
  useEffect(() => {
    if (initialTransaction) {
      setTxnId(initialTransaction.txn_id);
      setFeatures(initialTransaction.features);
      setSavedId(null);
      void runScore(initialTransaction.features, activeModelId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialTransaction]);

  // Score initial case on mount or when model switches
  useEffect(() => {
    void runScore(features, activeModelId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeModelId]);

  async function runScore(targetFeatures: TransactionFeatures, modelId: ModelId) {
    setLoading(true);
    setError(null);
    try {
      const res = await scoreTransaction(targetFeatures, modelId);
      setResult(res);
      setDecision(res.flagged ? 'confirm_fraud' : 'false_alarm');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to score transaction.');
    } finally {
      setLoading(false);
    }
  }

  function updateFeature(meta: FeatureMeta, rawValue: number) {
    const val =
      meta.type === 'int' || meta.type === 'binary' ? Math.round(rawValue) : Number(rawValue.toFixed(2));
    setFeatures((prev) => ({ ...prev, [meta.name]: val }));
    setSavedId(null);
  }

  function applySample(c: SampleCase) {
    setTxnId(c.txn_id);
    setFeatures(c.features);
    setSavedId(null);
    void runScore(c.features, activeModelId);
  }

  function applyCounterfactual() {
    const next: TransactionFeatures = { ...features, new_device: 0, foreign: 0 };
    setFeatures(next);
    setSavedId(null);
    void runScore(next, activeModelId);
  }

  async function handleSaveDecision(e: React.FormEvent) {
    e.preventDefault();
    if (!result) return;
    setSavingDecision(true);
    setError(null);
    try {
      const saved = await recordDecision({
        txn_id: txnId.trim() || 'MANUAL',
        model_id: result.model_id,
        score: result.score,
        decision,
        note,
        features,
      });
      setSavedId(saved.id);
      setNote('');
      onDecisionSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record analyst decision.');
    } finally {
      setSavingDecision(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Score & Explain</h1>
          <p className="text-sm text-ink-secondary mt-1 max-w-2xl">
            Submit any transaction over the eight model attributes to compute its fraud score and exact 256-subset
            Shapley attributions.
          </p>
        </div>

        <div className="inline-flex items-center p-1 bg-slate-100 rounded-lg border border-slate-200/80 self-start">
          {overview.models.map((m) => (
            <button
              key={m.model_id}
              onClick={() => onSelectModel(m.model_id)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                activeModelId === m.model_id
                  ? 'bg-white text-ink shadow-xs'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              {m.name}
            </button>
          ))}
        </div>
      </div>

      {/* Preset scenarios strip */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-ink-muted mr-1">Load preset:</span>
        {sampleCases.map((c) => {
          const isCurrent = txnId === c.txn_id;
          return (
            <button
              key={c.id}
              onClick={() => applySample(c)}
              className={`px-3 py-1.5 text-xs rounded-md border transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                isCurrent
                  ? 'border-accent bg-accent text-white'
                  : 'border-line bg-surface text-ink-secondary hover:text-ink hover:border-line-strong'
              }`}
            >
              {c.title}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="p-3.5 text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-lg">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* Left: Transaction Attribute Form */}
        <section className="xl:col-span-5 bg-surface border border-line rounded-lg p-5 space-y-5">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-line">
            <div>
              <h2 className="text-base font-semibold text-ink">Transaction Attributes</h2>
              <p className="text-xs text-ink-muted mt-0.5">Personal identifiers are excluded from model inputs</p>
            </div>
            <button
              type="button"
              onClick={() => {
                setTxnId('MANUAL');
                setFeatures(sampleCases[0]?.features ?? DEFAULT_FIG_7_3);
                setSavedId(null);
              }}
              className="inline-flex items-center gap-1 text-xs text-ink-secondary hover:text-ink cursor-pointer"
            >
              <RotateCcw className="h-3 w-3" />
              Reset
            </button>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="txn-id-input" className="text-xs font-medium text-ink">
              Reference ID
            </label>
            <input
              id="txn-id-input"
              type="text"
              value={txnId}
              onChange={(e) => setTxnId(e.target.value)}
              maxLength={40}
              className="w-full px-3 py-2 text-xs font-mono border border-line rounded-md bg-white text-ink"
              placeholder="e.g. RPT-0703"
            />
          </div>

          <div className="space-y-4">
            {overview.features.map((meta) => {
              const value = features[meta.name];
              if (meta.type === 'binary') {
                return (
                  <div key={meta.name} className="flex items-center justify-between gap-4 py-1">
                    <div>
                      <div className="text-xs font-medium text-ink">{meta.label}</div>
                      <div className="text-[11px] font-mono text-ink-muted">{meta.name}</div>
                    </div>
                    <div className="inline-flex items-center p-0.5 bg-slate-100 rounded-md border border-slate-200/80">
                      <button
                        type="button"
                        onClick={() => updateFeature(meta, 0)}
                        className={`px-3 py-1 text-xs rounded-[4px] font-medium transition-colors cursor-pointer ${
                          value === 0 ? 'bg-white text-ink shadow-xs' : 'text-ink-muted hover:text-ink'
                        }`}
                      >
                        No (0)
                      </button>
                      <button
                        type="button"
                        onClick={() => updateFeature(meta, 1)}
                        className={`px-3 py-1 text-xs rounded-[4px] font-medium transition-colors cursor-pointer ${
                          value === 1 ? 'bg-white text-ink shadow-xs' : 'text-ink-muted hover:text-ink'
                        }`}
                      >
                        Yes (1)
                      </button>
                    </div>
                  </div>
                );
              }

              return (
                <div key={meta.name} className="space-y-1.5">
                  <div className="flex items-baseline justify-between gap-2">
                    <label htmlFor={`feat-${meta.name}`} className="text-xs font-medium text-ink">
                      {meta.label}{' '}
                      <span className="font-mono font-normal text-ink-muted text-[11px]">({meta.name})</span>
                    </label>
                    <div className="flex items-center gap-1.5">
                      <input
                        type="number"
                        value={value}
                        min={meta.min}
                        max={meta.max}
                        step={meta.step}
                        onChange={(e) => {
                          const parsed = parseFloat(e.target.value);
                          if (!Number.isNaN(parsed)) updateFeature(meta, parsed);
                        }}
                        className="w-24 px-2 py-1 text-right text-xs font-mono tabular-nums border border-line rounded-md bg-white text-ink"
                      />
                      <span className="text-[11px] text-ink-muted w-7">{meta.unit}</span>
                    </div>
                  </div>
                  <input
                    id={`feat-${meta.name}`}
                    type="range"
                    min={meta.min}
                    max={meta.max}
                    step={meta.step}
                    value={Math.min(meta.max, Math.max(meta.min, value))}
                    onChange={(e) => updateFeature(meta, parseFloat(e.target.value))}
                    className="w-full xai-slider"
                  />
                </div>
              );
            })}
          </div>

          <button
            type="button"
            onClick={() => void runScore(features, activeModelId)}
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-white bg-accent rounded-lg hover:bg-accent-hover disabled:opacity-60 transition-colors cursor-pointer"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {loading ? 'Computing Exact Shapley...' : 'Score & Explain Transaction'}
          </button>
        </section>

        {/* Right: Score Result, Shapley Waterfall, Counterfactual, Record Decision */}
        <div className="xl:col-span-7 space-y-5">
          {result ? (
            <>
              {/* Score summary */}
              <section className="bg-surface border border-line rounded-lg p-5">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                  <div>
                    <div className="text-xs text-ink-muted">
                      {txnId} · {result.model_name}
                    </div>
                    <div className="flex items-baseline gap-3 mt-1">
                      <span className="font-mono tabular-nums text-4xl font-semibold text-ink">
                        {result.score.toFixed(4)}
                      </span>
                      <span
                        className={`text-sm font-semibold ${
                          result.flagged ? 'text-[#b42318]' : 'text-[#15803d]'
                        }`}
                      >
                        {result.flagged ? 'Alert Flagged' : 'Below Threshold'}
                      </span>
                    </div>
                    <div className="text-xs text-ink-secondary mt-1.5 font-mono tabular-nums">
                      Threshold {result.threshold.toFixed(3)} · Subsets {result.subsets_evaluated} · Background{' '}
                      {result.background_size} rows · {result.latency_ms.toFixed(1)} ms
                    </div>
                  </div>

                  {/* Mini risk meter */}
                  <div className="sm:w-52 space-y-1.5">
                    <div className="flex justify-between text-[11px] font-mono text-ink-muted">
                      <span>0.0</span>
                      <span>t={result.threshold.toFixed(2)}</span>
                      <span>1.0</span>
                    </div>
                    <div className="relative h-3 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full transition-all duration-300 ${
                          result.flagged ? 'bg-[#c83232]' : 'bg-[#1d5b99]'
                        }`}
                        style={{ width: `${Math.min(100, Math.max(1, result.score * 100))}%` }}
                      />
                      <div
                        className="absolute top-0 bottom-0 w-0.5 bg-ink"
                        style={{ left: `${Math.min(99, Math.max(1, result.threshold * 100))}%` }}
                        title={`Decision threshold ${result.threshold.toFixed(3)}`}
                      />
                    </div>
                    <div className="text-[11px] text-ink-muted text-right">
                      {result.flagged
                        ? `+${(result.score - result.threshold).toFixed(3)} above threshold`
                        : `${(result.threshold - result.score).toFixed(3)} below threshold`}
                    </div>
                  </div>
                </div>
              </section>

              {/* Shapley Waterfall */}
              <section className="bg-surface border border-line rounded-lg p-5 space-y-4">
                <div>
                  <h2 className="text-base font-semibold text-ink">Exact Shapley Attributions</h2>
                  <p className="text-xs text-ink-muted mt-0.5">
                    Ranked by magnitude |phi| · Additive log-odds decomposition over all 256 feature coalitions
                  </p>
                </div>

                <ShapWaterfallChart
                  attributions={result.attributions}
                  baseLogOdds={result.base_log_odds}
                  outputLogOdds={result.output_log_odds}
                />

                {/* Reconciliation strip */}
                <div className="pt-3 border-t border-line flex flex-wrap items-center justify-between gap-2 text-xs font-mono tabular-nums text-ink-secondary">
                  <span>
                    {result.base_log_odds.toFixed(4)} (base) + ({result.sum_phi >= 0 ? '+' : ''}
                    {result.sum_phi.toFixed(4)} sum) = <strong className="text-ink">{result.output_log_odds.toFixed(4)}</strong>
                  </span>
                  <span className="text-ink-muted">
                    additivity error {result.additivity_error.toExponential(2)}
                  </span>
                </div>
              </section>

              {/* Counterfactual check */}
              <section className="bg-surface border border-line rounded-lg p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div className="space-y-1">
                  <h3 className="text-sm font-semibold text-ink">Counterfactual Check</h3>
                  <p className="text-xs text-ink-secondary">{result.counterfactual.label}</p>
                  <p className="text-xs font-mono tabular-nums text-ink">
                    {result.counterfactual.original_score.toFixed(4)} →{' '}
                    {result.counterfactual.modified_score.toFixed(4)} (delta{' '}
                    {result.counterfactual.delta >= 0 ? '+' : ''}
                    {result.counterfactual.delta.toFixed(4)}) ·{' '}
                    <span className={result.counterfactual.still_flagged ? 'text-[#b42318]' : 'text-[#15803d]'}>
                      {result.counterfactual.still_flagged ? 'still flagged' : 'alert cleared'}
                    </span>
                  </p>
                </div>
                <button
                  type="button"
                  disabled={!result.counterfactual.changed}
                  onClick={applyCounterfactual}
                  className="px-3.5 py-2 text-xs font-medium border border-line rounded-md text-ink hover:bg-slate-50 disabled:opacity-40 disabled:cursor-default cursor-pointer whitespace-nowrap shrink-0"
                >
                  Apply to form
                </button>
              </section>

              {/* Record Analyst Decision */}
              <section className="bg-surface border border-line rounded-lg p-5">
                <div className="mb-3">
                  <h3 className="text-sm font-semibold text-ink">Record Analyst Decision</h3>
                  <p className="text-xs text-ink-muted mt-0.5">
                    Explanations identify factors to verify, not proof of fraud. Log the outcome of your review.
                  </p>
                </div>
                <form onSubmit={handleSaveDecision} className="space-y-3">
                  <div className="flex flex-wrap gap-2">
                    {(
                      [
                        { id: 'confirm_fraud', label: 'Confirm Fraud' },
                        { id: 'false_alarm', label: 'False Alarm' },
                        { id: 'escalate', label: 'Escalate Review' },
                      ] as const
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setDecision(opt.id)}
                        className={`px-3 py-1.5 text-xs font-medium rounded-md border transition-colors cursor-pointer ${
                          decision === opt.id
                            ? 'bg-accent text-white border-accent'
                            : 'bg-white text-ink-secondary border-line hover:text-ink'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                  <div className="flex flex-col sm:flex-row gap-2">
                    <input
                      type="text"
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      maxLength={500}
                      placeholder="Optional verification note (e.g. customer confirmed travel)"
                      className="flex-1 px-3 py-2 text-xs border border-line rounded-md bg-white text-ink"
                    />
                    <button
                      type="submit"
                      disabled={savingDecision}
                      className="inline-flex items-center justify-center gap-1.5 px-4 py-2 text-xs font-medium text-white bg-accent rounded-md hover:bg-accent-hover disabled:opacity-60 cursor-pointer whitespace-nowrap shrink-0"
                    >
                      {savingDecision ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : savedId ? (
                        <Check className="h-3.5 w-3.5" />
                      ) : null}
                      {savedId ? `Saved (#${savedId})` : 'Save Decision'}
                    </button>
                  </div>
                </form>
              </section>
            </>
          ) : (
            <div className="bg-surface border border-line rounded-lg p-12 text-center text-sm text-ink-muted">
              {loading ? 'Computing exact 256-subset Shapley attributions...' : 'Submit a transaction to inspect its risk score and attributions.'}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
