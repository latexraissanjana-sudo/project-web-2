import { useState } from 'react';
import { ArrowRight, Download } from 'lucide-react';
import type { DecisionKind, DecisionsResponse, TransactionFeatures } from '../types';

interface DecisionsViewProps {
  data: DecisionsResponse;
  onInspectTransaction: (txn: { txn_id: string; features: TransactionFeatures }) => void;
  onGoExplain: () => void;
}

const DECISION_META: Record<DecisionKind, { label: string; className: string }> = {
  confirm_fraud: { label: 'Confirmed fraud', className: 'text-[#b42318] font-medium' },
  false_alarm: { label: 'False alarm', className: 'text-[#15803d] font-medium' },
  escalate: { label: 'Escalated review', className: 'text-[#b45309] font-medium' },
};

function escapeCsv(val: string | number): string {
  const s = String(val);
  if (s.includes(',') || s.includes('"') || s.includes('\n')) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

export function DecisionsView({ data, onInspectTransaction, onGoExplain }: DecisionsViewProps) {
  const [filter, setFilter] = useState<'all' | DecisionKind>('all');

  const rows =
    filter === 'all' ? data.decisions : data.decisions.filter((d) => d.decision === filter);

  function exportCsv() {
    const header = [
      'id',
      'recorded_at',
      'txn_id',
      'model',
      'score',
      'threshold',
      'decision',
      'note',
      'amount',
      'hour',
      'dist_home_km',
      'txn_last_24h',
      'amt_to_avg',
      'new_device',
      'foreign',
      'account_age_days',
    ];
    const lines = [
      header.join(','),
      ...rows.map((r) =>
        [
          r.id,
          r.recorded_at,
          r.txn_id,
          r.model_name,
          r.score,
          r.threshold,
          r.decision,
          r.note,
          r.features.amount,
          r.features.hour,
          r.features.dist_home_km,
          r.features.txn_last_24h,
          r.features.amt_to_avg,
          r.features.new_device,
          r.features.foreign,
          r.features.account_age_days,
        ]
          .map(escapeCsv)
          .join(','),
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'analyst_decisions.csv';
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Analyst Decision Log</h1>
          <p className="text-sm text-ink-secondary mt-1">
            In-memory audit trail of review outcomes recorded during this session for feedback and governance.
          </p>
        </div>

        <button
          onClick={exportCsv}
          disabled={rows.length === 0}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium border border-line bg-surface rounded-lg text-ink hover:bg-slate-50 disabled:opacity-40 cursor-pointer disabled:cursor-default whitespace-nowrap shrink-0 self-start"
        >
          <Download className="h-3.5 w-3.5" />
          Download CSV
        </button>
      </div>

      {/* Summary strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 bg-surface border border-line rounded-lg divide-y sm:divide-y-0 sm:divide-x divide-line">
        <div className="p-4">
          <div className="text-xs text-ink-muted">Total Logged</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-ink mt-1">
            {data.counts.total}
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">Confirmed Fraud</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-[#b42318] mt-1">
            {data.counts.confirm_fraud}
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">False Alarms</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-[#15803d] mt-1">
            {data.counts.false_alarm}
          </div>
        </div>
        <div className="p-4">
          <div className="text-xs text-ink-muted">Escalated</div>
          <div className="font-mono tabular-nums text-2xl font-semibold text-[#b45309] mt-1">
            {data.counts.escalate}
          </div>
        </div>
      </div>

      {/* Filter */}
      <div className="inline-flex flex-wrap items-center gap-1 p-1 bg-slate-100 rounded-lg border border-slate-200/80">
        {(
          [
            { id: 'all', label: 'All' },
            { id: 'confirm_fraud', label: 'Confirmed Fraud' },
            { id: 'false_alarm', label: 'False Alarms' },
            { id: 'escalate', label: 'Escalated' },
          ] as const
        ).map((f) => (
          <button
            key={f.id}
            onClick={() => setFilter(f.id)}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
              filter === f.id ? 'bg-white text-ink shadow-xs' : 'text-ink-secondary hover:text-ink'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="bg-surface border border-line rounded-lg overflow-hidden">
        {rows.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <div className="text-sm font-medium text-ink">No decisions recorded yet</div>
            <p className="text-xs text-ink-muted max-w-md mx-auto">
              Score a transaction and inspect its Shapley explanation to record whether it was confirmed fraud, a false
              alarm, or escalated for customer verification.
            </p>
            <button
              onClick={onGoExplain}
              className="px-4 py-2 text-xs font-medium text-white bg-accent rounded-lg hover:bg-accent-hover cursor-pointer"
            >
              Score First Transaction
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50/70 text-ink-muted border-b border-line">
                  <th className="py-2.5 px-4 text-left font-medium">Log ID</th>
                  <th className="py-2.5 px-3 text-left font-medium">Transaction</th>
                  <th className="py-2.5 px-3 text-left font-medium">Model</th>
                  <th className="py-2.5 px-3 text-right font-medium">Score</th>
                  <th className="py-2.5 px-3 text-left font-medium">Decision</th>
                  <th className="py-2.5 px-3 text-left font-medium">Analyst Note</th>
                  <th className="py-2.5 px-3 text-right font-medium">Recorded</th>
                  <th className="py-2.5 px-4 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((r) => {
                  const meta = DECISION_META[r.decision];
                  return (
                    <tr key={r.id} className="hover:bg-slate-50 transition-colors">
                      <td className="py-2.5 px-4 font-mono text-ink-muted whitespace-nowrap">#{r.id}</td>
                      <td className="py-2.5 px-3 font-mono text-ink font-medium whitespace-nowrap">
                        {r.txn_id}
                      </td>
                      <td className="py-2.5 px-3 text-ink-secondary whitespace-nowrap">{r.model_name}</td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink">
                        {r.score.toFixed(4)}
                      </td>
                      <td className={`py-2.5 px-3 whitespace-nowrap ${meta.className}`}>{meta.label}</td>
                      <td className="py-2.5 px-3 text-ink-secondary max-w-xs truncate">
                        {r.note || '—'}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink-muted whitespace-nowrap">
                        {new Date(r.recorded_at).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                          second: '2-digit',
                        })}
                      </td>
                      <td className="py-2.5 px-4 text-right whitespace-nowrap">
                        <button
                          onClick={() => onInspectTransaction({ txn_id: r.txn_id, features: r.features })}
                          className="inline-flex items-center gap-1 text-accent font-medium hover:underline cursor-pointer"
                        >
                          Re-open <ArrowRight className="h-3 w-3" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
