import { useEffect, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import { fetchThresholdMetrics } from '../api';
import type { ModelId, OverviewResponse, ThresholdResponse } from '../types';
import {
  ConfusionMatrixGrid,
  GlobalImportanceChart,
  ModelComparisonChart,
  PrecisionRecallChart,
} from './Charts';

interface OverviewViewProps {
  overview: OverviewResponse;
  activeModelId: ModelId;
  onSelectModel: (id: ModelId) => void;
  onOpenExplain: () => void;
}

export function OverviewView({
  overview,
  activeModelId,
  onSelectModel,
  onOpenExplain,
}: OverviewViewProps) {
  const activeModel =
    overview.models.find((m) => m.model_id === activeModelId) ?? overview.models[2];

  const [threshold, setThreshold] = useState<number>(activeModel.threshold);
  const [liveThreshold, setLiveThreshold] = useState<ThresholdResponse | null>(null);
  const [loadingThreshold, setLoadingThreshold] = useState(false);
  const [showReference, setShowReference] = useState(false);

  // Sync threshold slider when active model changes
  useEffect(() => {
    setThreshold(activeModel.threshold);
    setLiveThreshold(null);
  }, [activeModelId, activeModel.threshold]);

  // Debounced live threshold evaluation on backend
  useEffect(() => {
    if (Math.abs(threshold - activeModel.threshold) < 0.0005) {
      setLiveThreshold(null);
      return;
    }
    const handle = setTimeout(() => {
      setLoadingThreshold(true);
      fetchThresholdMetrics(activeModelId, threshold)
        .then((res) => setLiveThreshold(res))
        .catch(() => setLiveThreshold(null))
        .finally(() => setLoadingThreshold(false));
    }, 120);
    return () => clearTimeout(handle);
  }, [activeModelId, threshold, activeModel.threshold]);

  const currentTest = liveThreshold ? liveThreshold.test : {
    threshold: activeModel.threshold,
    tp: activeModel.confusion_matrix.tp,
    fp: activeModel.confusion_matrix.fp,
    tn: activeModel.confusion_matrix.tn,
    fn: activeModel.confusion_matrix.fn,
    alerts: activeModel.alerts,
    frauds_caught: activeModel.frauds_caught,
    total_frauds: activeModel.total_frauds,
    precision: activeModel.precision,
    recall: activeModel.recall,
    f1: activeModel.f1,
    accuracy: activeModel.accuracy,
  };

  const globalItems = overview.global_importance[activeModelId] ?? [];
  const offRef = overview.offline_reference;
  const baselineFraudRate = overview.dataset.test_frauds / Math.max(overview.dataset.test_size, 1);

  return (
    <div className="space-y-6">
      {/* Page intro + model switcher */}
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Model Overview</h1>
          <p className="text-sm text-ink-secondary mt-1 max-w-2xl">
            {overview.dataset.total.toLocaleString()} synthetic transactions ·{' '}
            {overview.dataset.frauds.toLocaleString()} frauds (
            {(overview.dataset.fraud_rate * 100).toFixed(2)}%) · Stratified split{' '}
            {overview.dataset.train_size.toLocaleString()} / {overview.dataset.val_size.toLocaleString()} /{' '}
            {overview.dataset.test_size.toLocaleString()}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center p-1 bg-slate-100 rounded-lg border border-slate-200/80">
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
          <button
            onClick={onOpenExplain}
            className="px-4 py-2 text-xs font-medium text-white bg-accent rounded-lg hover:bg-accent-hover transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            Score Transaction
          </button>
        </div>
      </div>

      {/* Primary KPI row */}
      <div className="grid grid-cols-2 lg:grid-cols-5 bg-surface border border-line rounded-lg divide-y lg:divide-y-0 lg:divide-x divide-line">
        <div className="p-4">
          <div className="text-xs text-ink-muted">Precision</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {currentTest.precision.toFixed(3)}
          </div>
          <div className="text-[11px] text-ink-muted mt-0.5 tabular-nums">
            {currentTest.frauds_caught} of {currentTest.alerts} alerts
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">Recall</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {currentTest.recall.toFixed(3)}
          </div>
          <div className="text-[11px] text-ink-muted mt-0.5 tabular-nums">
            {currentTest.frauds_caught} of {currentTest.total_frauds} frauds
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">F1-score</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {currentTest.f1.toFixed(3)}
          </div>
          <div className="text-[11px] text-ink-muted mt-0.5 tabular-nums">
            Threshold {threshold.toFixed(3)}
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">ROC-AUC</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {activeModel.roc_auc.toFixed(3)}
          </div>
          <div className="text-[11px] text-ink-muted mt-0.5 tabular-nums">
            Val {activeModel.val_roc_auc.toFixed(3)}
          </div>
        </div>
        <div className="p-4 col-span-2 lg:col-span-1">
          <div className="text-xs text-ink-muted">PR-AUC</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {activeModel.pr_auc.toFixed(3)}
          </div>
          <div className="text-[11px] text-ink-muted mt-0.5 tabular-nums">
            Val {activeModel.val_pr_auc.toFixed(3)} · Accuracy {(currentTest.accuracy * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      {/* Model comparison + Global importance */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-stretch">
        <section className="xl:col-span-7 bg-surface border border-line rounded-lg p-5 flex flex-col">
          <div className="flex flex-wrap items-start justify-between gap-2 mb-4">
            <div>
              <h2 className="text-base font-semibold text-ink">Model Comparison</h2>
              <p className="text-xs text-ink-muted mt-0.5">
                Test set performance ({overview.dataset.test_size.toLocaleString()} records) · Selected by validation PR-AUC:{' '}
                <span className="text-ink font-medium">
                  {overview.models.find((m) => m.model_id === overview.selected_model)?.name}
                </span>
              </p>
            </div>
            <button
              onClick={() => setShowReference((prev) => !prev)}
              className="text-xs text-accent hover:underline whitespace-nowrap shrink-0 cursor-pointer"
            >
              {showReference ? 'Hide report ref' : 'Compare w/ report Table 7.1'}
            </button>
          </div>

          <ModelComparisonChart
            models={overview.models}
            activeModelId={activeModelId}
            onSelectModel={onSelectModel}
          />

          <div className="mt-4 pt-4 border-t border-line overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-ink-muted border-b border-line">
                  <th className="py-2 text-left font-medium">Model</th>
                  <th className="py-2 text-right font-medium">Threshold</th>
                  <th className="py-2 text-right font-medium">Precision</th>
                  <th className="py-2 text-right font-medium">Recall</th>
                  <th className="py-2 text-right font-medium">F1</th>
                  <th className="py-2 text-right font-medium">ROC-AUC</th>
                  <th className="py-2 text-right font-medium">PR-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {overview.models.map((m) => {
                  const isActive = m.model_id === activeModelId;
                  const refRow = offRef.models.find((r) => r.model_id === m.model_id);
                  return (
                    <tr
                      key={m.model_id}
                      onClick={() => onSelectModel(m.model_id)}
                      className={`cursor-pointer transition-colors ${
                        isActive ? 'bg-slate-50 font-medium text-ink' : 'text-ink-secondary hover:bg-slate-50/70'
                      }`}
                    >
                      <td className="py-2.5 pr-3 whitespace-nowrap">
                        {m.name}
                        {m.model_id === overview.selected_model && (
                          <span className="ml-2 text-[11px] text-accent font-normal">· selected</span>
                        )}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">{m.threshold.toFixed(3)}</td>
                      <td className="py-2.5 text-right font-mono tabular-nums">
                        {m.precision.toFixed(3)}
                        {showReference && refRow && (
                          <span className="block text-[10px] text-ink-muted">ref {refRow.precision.toFixed(3)}</span>
                        )}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">
                        {m.recall.toFixed(3)}
                        {showReference && refRow && (
                          <span className="block text-[10px] text-ink-muted">ref {refRow.recall.toFixed(3)}</span>
                        )}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">
                        {m.f1.toFixed(3)}
                        {showReference && refRow && (
                          <span className="block text-[10px] text-ink-muted">ref {refRow.f1.toFixed(3)}</span>
                        )}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">
                        {m.roc_auc.toFixed(3)}
                        {showReference && refRow && (
                          <span className="block text-[10px] text-ink-muted">ref {refRow.roc_auc.toFixed(3)}</span>
                        )}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">
                        {m.pr_auc.toFixed(3)}
                        {showReference && refRow && (
                          <span className="block text-[10px] text-ink-muted">ref {refRow.pr_auc.toFixed(3)}</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <section className="xl:col-span-5 bg-surface border border-line rounded-lg p-5 flex flex-col">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-ink">Global Feature Importance</h2>
            <p className="text-xs text-ink-muted mt-0.5">
              Mean |Shapley value| in log-odds for {activeModel.name} · Exact 256-subset coalition averages
            </p>
          </div>
          <div className="flex-1 flex flex-col justify-center">
            <GlobalImportanceChart items={globalItems} />
          </div>
          <p className="text-xs text-ink-muted mt-4 pt-3 border-t border-line leading-relaxed">
            Accuracy alone ({(currentTest.accuracy * 100).toFixed(1)}%) is misleading on imbalanced payment streams;
            always classifying every record as genuine yields{' '}
            {((1 - baselineFraudRate) * 100).toFixed(1)}% accuracy.
          </p>
        </section>
      </div>

      {/* Interactive Threshold & Confusion Matrix + PR Curve */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-stretch">
        <section className="xl:col-span-6 bg-surface border border-line rounded-lg p-5 space-y-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink">Decision Threshold & Confusion Matrix</h2>
              <p className="text-xs text-ink-muted mt-0.5">
                {activeModel.name} · Adjust cutoff to inspect the fraud-caught vs false-alarm trade-off
              </p>
            </div>
            <button
              onClick={() => setThreshold(activeModel.threshold)}
              disabled={Math.abs(threshold - activeModel.threshold) < 0.001}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs text-ink-secondary border border-line rounded-md hover:bg-slate-50 disabled:opacity-40 cursor-pointer disabled:cursor-default whitespace-nowrap shrink-0"
            >
              <RotateCcw className="h-3 w-3" />
              Val optimal ({activeModel.threshold.toFixed(3)})
            </button>
          </div>

          <div className="space-y-2 py-2 border-y border-line">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="threshold-slider" className="font-medium text-ink">
                Alert threshold
              </label>
              <span className="font-mono tabular-nums font-semibold text-ink">
                {threshold.toFixed(3)}
                {loadingThreshold ? ' · updating' : ''}
              </span>
            </div>
            <input
              id="threshold-slider"
              type="range"
              min={0.02}
              max={0.95}
              step={0.005}
              value={threshold}
              onChange={(e) => setThreshold(parseFloat(e.target.value))}
              className="w-full xai-slider"
            />
            <div className="flex justify-between text-[11px] font-mono text-ink-muted">
              <span>0.02 (high recall)</span>
              <span>0.50</span>
              <span>0.95 (high precision)</span>
            </div>
          </div>

          <ConfusionMatrixGrid
            cm={{
              tn: currentTest.tn,
              fp: currentTest.fp,
              fn: currentTest.fn,
              tp: currentTest.tp,
            }}
          />
        </section>

        <section className="xl:col-span-6 bg-surface border border-line rounded-lg p-5 space-y-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-ink">Precision–Recall Curve</h2>
              <p className="text-xs text-ink-muted mt-0.5">
                Dashed baseline marks random guessing ({(baselineFraudRate * 100).toFixed(2)}%) · Marker tracks active threshold
              </p>
            </div>
            <span className="font-mono tabular-nums text-xs text-ink font-medium whitespace-nowrap">
              AP {activeModel.pr_auc.toFixed(3)}
            </span>
          </div>

          <PrecisionRecallChart
            points={activeModel.pr_curve}
            baselineRate={baselineFraudRate}
            activeRecall={currentTest.recall}
            activePrecision={currentTest.precision}
          />

          <div className="overflow-x-auto pt-2 border-t border-line">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-ink-muted border-b border-line">
                  <th className="py-1.5 text-left font-medium">Threshold</th>
                  <th className="py-1.5 text-right font-medium">Alerts</th>
                  <th className="py-1.5 text-right font-medium">Caught</th>
                  <th className="py-1.5 text-right font-medium">Precision</th>
                  <th className="py-1.5 text-right font-medium">Recall</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {activeModel.threshold_table.slice(0, 6).map((row) => (
                  <tr
                    key={row.threshold}
                    onClick={() => setThreshold(row.threshold)}
                    className={`cursor-pointer transition-colors ${
                      Math.abs(row.threshold - threshold) < 0.005
                        ? 'bg-slate-100 text-ink font-medium'
                        : 'text-ink-secondary hover:bg-slate-50'
                    }`}
                  >
                    <td className="py-1.5 font-mono tabular-nums">{row.threshold.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{row.alerts.toLocaleString()}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{row.frauds_caught}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{row.precision.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{row.recall.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
