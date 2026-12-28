import { useEffect, useState } from 'react';
import { ArrowRight, ChevronLeft, ChevronRight, Search } from 'lucide-react';
import { fetchTransactions } from '../api';
import type { ModelId, OverviewResponse, TransactionFeatures, TransactionsResponse } from '../types';

interface TransactionsViewProps {
  overview: OverviewResponse;
  activeModelId: ModelId;
  onSelectModel: (id: ModelId) => void;
  onInspectTransaction: (txn: { txn_id: string; features: TransactionFeatures }) => void;
}

const FILTERS = [
  { id: 'all', label: 'All Records' },
  { id: 'flagged', label: 'Flagged Alerts' },
  { id: 'fraud', label: 'Actual Fraud' },
  { id: 'false_alarm', label: 'False Alarms' },
  { id: 'missed', label: 'Missed Fraud' },
  { id: 'genuine', label: 'Genuine' },
] as const;

const OUTCOME_LABELS: Record<string, { text: string; className: string }> = {
  true_positive: { text: 'Caught fraud', className: 'text-[#15803d] font-medium' },
  false_positive: { text: 'False alarm', className: 'text-[#b45309] font-medium' },
  false_negative: { text: 'Missed fraud', className: 'text-[#b42318] font-medium' },
  true_negative: { text: 'Genuine clear', className: 'text-ink-muted' },
};

export function TransactionsView({
  overview,
  activeModelId,
  onSelectModel,
  onInspectTransaction,
}: TransactionsViewProps) {
  const [filter, setFilter] = useState<string>('flagged');
  const [search, setSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const limit = 25;
  const [data, setData] = useState<TransactionsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setOffset(0);
  }, [filter, search, activeModelId]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const timer = setTimeout(() => {
      fetchTransactions({ modelId: activeModelId, filter, search, limit, offset })
        .then((res) => {
          if (!cancelled) setData(res);
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load transactions.');
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 100);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [activeModelId, filter, search, offset]);

  const total = data?.total ?? 0;
  const end = Math.min(total, offset + limit);

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Test Transactions</h1>
          <p className="text-sm text-ink-secondary mt-1">
            Browse the {overview.dataset.test_size.toLocaleString()} held-out test records sorted highest-risk first.
            Click any row to compute exact Shapley attributions.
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

      {/* Filter & Search bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1 p-1 bg-slate-100 rounded-lg border border-slate-200/80">
          {FILTERS.map((f) => (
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

        <div className="relative w-full md:w-64">
          <Search className="h-3.5 w-3.5 text-ink-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ID (e.g. TXN-1420)"
            className="w-full pl-8 pr-3 py-2 text-xs font-mono border border-line rounded-lg bg-surface text-ink"
          />
        </div>
      </div>

      {error && (
        <div className="p-3.5 text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-lg">
          {error}
        </div>
      )}

      {/* High-density table */}
      <div className="bg-surface border border-line rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50/70 text-ink-muted border-b border-line">
                <th className="py-2.5 px-4 text-left font-medium">Transaction ID</th>
                <th className="py-2.5 px-3 text-right font-medium">Score</th>
                <th className="py-2.5 px-3 text-left font-medium">Outcome</th>
                <th className="py-2.5 px-3 text-right font-medium">Amount</th>
                <th className="py-2.5 px-3 text-right font-medium">Hour</th>
                <th className="py-2.5 px-3 text-right font-medium">Distance</th>
                <th className="py-2.5 px-3 text-right font-medium">Amt / Avg</th>
                <th className="py-2.5 px-3 text-right font-medium">Age</th>
                <th className="py-2.5 px-3 text-center font-medium">New Dev / Intl</th>
                <th className="py-2.5 px-4 text-right font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && !data ? (
                Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i} className="animate-pulse">
                    <td colSpan={10} className="py-3 px-4">
                      <div className="h-3.5 bg-slate-100 rounded w-full" />
                    </td>
                  </tr>
                ))
              ) : data && data.rows.length > 0 ? (
                data.rows.map((row) => {
                  const outcome = OUTCOME_LABELS[row.outcome];
                  return (
                    <tr
                      key={row.txn_id}
                      onClick={() => onInspectTransaction({ txn_id: row.txn_id, features: row.features })}
                      className="hover:bg-slate-50 cursor-pointer transition-colors"
                    >
                      <td className="py-2.5 px-4 font-mono text-ink font-medium whitespace-nowrap">
                        {row.txn_id}
                      </td>
                      <td
                        className={`py-2.5 px-3 text-right font-mono tabular-nums font-medium ${
                          row.flagged ? 'text-[#b42318]' : 'text-ink-secondary'
                        }`}
                      >
                        {row.score.toFixed(4)}
                      </td>
                      <td className={`py-2.5 px-3 whitespace-nowrap ${outcome.className}`}>{outcome.text}</td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink">
                        {row.features.amount.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink-secondary">
                        {row.features.hour}:00
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink-secondary">
                        {row.features.dist_home_km.toFixed(1)} km
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink-secondary">
                        {row.features.amt_to_avg.toFixed(2)}x
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-ink-secondary">
                        {row.features.account_age_days} d
                      </td>
                      <td className="py-2.5 px-3 text-center text-ink-secondary whitespace-nowrap">
                        {row.features.new_device ? 'New' : 'Known'} · {row.features.foreign ? 'Intl' : 'Dom'}
                      </td>
                      <td className="py-2.5 px-4 text-right whitespace-nowrap">
                        <span className="inline-flex items-center gap-1 text-accent font-medium">
                          Explain <ArrowRight className="h-3 w-3" />
                        </span>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={10} className="py-12 px-4 text-center text-ink-muted">
                    No transactions match the current filter and search query.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between gap-4 px-4 py-3 border-t border-line text-xs text-ink-secondary">
          <span className="tabular-nums">
            {total === 0 ? '0 results' : `Showing ${offset + 1}–${end} of ${total.toLocaleString()} records`}
            {data ? ` · threshold ${data.threshold.toFixed(3)}` : ''}
          </span>
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setOffset((o) => Math.max(0, o - limit))}
              disabled={offset === 0}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 border border-line rounded-md hover:bg-slate-50 disabled:opacity-40 cursor-pointer disabled:cursor-default"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
              Prev
            </button>
            <button
              onClick={() => setOffset((o) => o + limit)}
              disabled={offset + limit >= total}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 border border-line rounded-md hover:bg-slate-50 disabled:opacity-40 cursor-pointer disabled:cursor-default"
            >
              Next
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
