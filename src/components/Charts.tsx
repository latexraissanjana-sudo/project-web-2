import { useState } from 'react';
import type {
  Attribution,
  ConfusionMatrix,
  GlobalImportanceItem,
  ModelSummary,
  PrPoint,
} from '../types';

export function ModelComparisonChart({
  models,
  activeModelId,
  onSelectModel,
}: {
  models: ModelSummary[];
  activeModelId: string;
  onSelectModel: (id: ModelSummary['model_id']) => void;
}) {
  const [hovered, setHovered] = useState<{ model: string; metric: string; value: number } | null>(null);

  const series = [
    { key: 'precision' as const, label: 'Precision', color: '#1e3a5f' },
    { key: 'recall' as const, label: 'Recall', color: '#d97706' },
    { key: 'f1' as const, label: 'F1-score', color: '#15803d' },
    { key: 'pr_auc' as const, label: 'PR-AUC', color: '#c83232' },
  ];

  const maxVal = Math.max(
    0.45,
    ...models.flatMap((m) => series.map((s) => m[s.key])),
  );
  const ceilVal = Math.ceil(maxVal * 10) / 10;

  const width = 620;
  const height = 240;
  const pad = { top: 20, right: 20, bottom: 44, left: 46 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const groupW = plotW / Math.max(models.length, 1);
  const barW = Math.min(26, (groupW - 44) / series.length);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => +(ceilVal * t).toFixed(2));

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-4 text-xs text-ink-secondary">
          {series.map((s) => (
            <span key={s.key} className="inline-flex items-center gap-1.5 whitespace-nowrap">
              <span className="h-2.5 w-2.5 rounded-[2px]" style={{ backgroundColor: s.color }} />
              {s.label}
            </span>
          ))}
        </div>
        <div className="h-4 text-xs font-mono tabular-nums text-ink-secondary">
          {hovered ? `${hovered.model} · ${hovered.metric}: ${hovered.value.toFixed(3)}` : 'Hover a bar to inspect'}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto block"
        role="img"
        aria-label="Comparison of Logistic Regression, Random Forest, and Gradient Boosting metrics"
      >
        {ticks.map((tick) => {
          const y = pad.top + plotH - (tick / ceilVal) * plotH;
          return (
            <g key={tick}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={y}
                y2={y}
                stroke={tick === 0 ? '#cbd5e1' : '#e2e8f0'}
                strokeWidth="1"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                className="fill-[#64748b] text-[10px]"
                style={{ fontFamily: 'IBM Plex Mono, monospace' }}
              >
                {tick.toFixed(2)}
              </text>
            </g>
          );
        })}

        {models.map((m, gi) => {
          const gx = pad.left + gi * groupW;
          const totalBarsW = series.length * barW + (series.length - 1) * 4;
          const startX = gx + (groupW - totalBarsW) / 2;
          const isActive = m.model_id === activeModelId;

          return (
            <g
              key={m.model_id}
              onClick={() => onSelectModel(m.model_id)}
              className="cursor-pointer"
            >
              {isActive && (
                <rect
                  x={gx + 10}
                  y={pad.top - 6}
                  width={groupW - 20}
                  height={plotH + 34}
                  rx="6"
                  fill="#f1f5f9"
                  opacity="0.7"
                />
              )}
              {series.map((s, si) => {
                const val = m[s.key];
                const bh = Math.max(2, (val / ceilVal) * plotH);
                const x = startX + si * (barW + 4);
                const y = pad.top + plotH - bh;
                return (
                  <rect
                    key={s.key}
                    x={x}
                    y={y}
                    width={barW}
                    height={bh}
                    rx="2"
                    fill={s.color}
                    opacity={
                      hovered && (hovered.model !== m.name || hovered.metric !== s.label) ? 0.55 : 1
                    }
                    className="transition-opacity duration-150"
                    onMouseEnter={() => setHovered({ model: m.name, metric: s.label, value: val })}
                    onMouseLeave={() => setHovered(null)}
                  />
                );
              })}
              <text
                x={gx + groupW / 2}
                y={height - 14}
                textAnchor="middle"
                className={`text-[11px] ${isActive ? 'fill-[#0f172a] font-semibold' : 'fill-[#475569] font-medium'}`}
              >
                {m.name}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function GlobalImportanceChart({ items }: { items: GlobalImportanceItem[] }) {
  const maxVal = Math.max(0.05, ...items.map((i) => i.mean_abs_shap));
  return (
    <div className="space-y-2.5" role="list" aria-label="Global feature importance by mean absolute Shapley value">
      {items.map((item) => {
        const pct = (item.mean_abs_shap / maxVal) * 100;
        return (
          <div key={item.feature} className="grid grid-cols-[140px_1fr_64px] items-center gap-3" role="listitem">
            <div className="min-w-0">
              <div className="text-xs font-medium text-ink truncate">{item.label}</div>
              <div className="text-[11px] font-mono text-ink-muted truncate">{item.feature}</div>
            </div>
            <div className="h-5 bg-slate-100 rounded-[3px] overflow-hidden relative">
              <div
                className="h-full bg-[#1e3a5f] rounded-[3px] transition-all duration-300"
                style={{ width: `${Math.max(1.5, pct)}%` }}
              />
            </div>
            <div className="text-right text-xs font-mono tabular-nums text-ink">
              {item.mean_abs_shap.toFixed(4)}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function ShapWaterfallChart({
  attributions,
  baseLogOdds,
  outputLogOdds,
}: {
  attributions: Attribution[];
  baseLogOdds: number;
  outputLogOdds: number;
}) {
  const maxAbs = Math.max(0.15, ...attributions.map((a) => a.abs_phi));

  const formatVal = (a: Attribution) => {
    if (a.unit === 'binary') return a.value === 1 ? '1 (Yes)' : '0 (No)';
    if (a.unit === 'INR') return `${a.value.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
    if (a.unit === 'hr') return `${a.value}:00`;
    if (a.unit === 'x') return `${a.value.toFixed(2)}x`;
    if (a.unit === 'km') return `${a.value.toFixed(2)} km`;
    if (a.unit === 'days') return `${a.value} d`;
    return String(a.value);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-secondary">
        <div className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-[2px] bg-[#c83232]" />
            Raises fraud risk (+log-odds)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-[2px] bg-[#1d5b99]" />
            Lowers fraud risk (-log-odds)
          </span>
        </div>
        <span className="font-mono tabular-nums text-ink-muted">
          base {baseLogOdds.toFixed(3)} → f(x) {outputLogOdds.toFixed(3)}
        </span>
      </div>

      <div className="space-y-2">
        {attributions.map((a) => {
          const widthPct = (a.abs_phi / maxAbs) * 50;
          const isPos = a.phi >= 0;
          return (
            <div
              key={a.feature}
              className="grid grid-cols-[150px_1fr_76px] sm:grid-cols-[175px_1fr_80px] items-center gap-3 py-0.5"
            >
              <div className="min-w-0 text-right pr-1">
                <div className="text-xs font-medium text-ink truncate">{a.label}</div>
                <div className="text-[11px] font-mono tabular-nums text-ink-muted truncate">
                  {a.feature} = {formatVal(a)}
                </div>
              </div>

              <div className="relative h-6 bg-slate-50 border border-slate-100 rounded-[3px] flex items-center">
                {/* Zero axis centerline */}
                <div className="absolute left-1/2 top-0 bottom-0 w-px bg-slate-300 z-10" />
                {isPos ? (
                  <div
                    className="h-4 bg-[#c83232] rounded-r-[2px] transition-all duration-200"
                    style={{
                      position: 'absolute',
                      left: '50%',
                      width: `${Math.max(0.8, widthPct)}%`,
                    }}
                  />
                ) : (
                  <div
                    className="h-4 bg-[#1d5b99] rounded-l-[2px] transition-all duration-200"
                    style={{
                      position: 'absolute',
                      right: '50%',
                      width: `${Math.max(0.8, widthPct)}%`,
                    }}
                  />
                )}
              </div>

              <div
                className={`text-right text-xs font-mono tabular-nums font-medium ${
                  isPos ? 'text-[#b42318]' : 'text-[#1d5b99]'
                }`}
              >
                {isPos ? '+' : ''}
                {a.phi.toFixed(4)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function PrecisionRecallChart({
  points,
  baselineRate,
  activeRecall,
  activePrecision,
}: {
  points: PrPoint[];
  baselineRate: number;
  activeRecall: number;
  activePrecision: number;
}) {
  const width = 460;
  const height = 220;
  const pad = { top: 16, right: 16, bottom: 38, left: 46 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const sx = (r: number) => pad.left + r * plotW;
  const sy = (p: number) => pad.top + plotH - p * plotH;

  const pathD = points
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${sx(pt.recall).toFixed(1)} ${sy(pt.precision).toFixed(1)}`)
    .join(' ');
  const areaD =
    points.length > 0
      ? `${pathD} L ${sx(points[points.length - 1].recall).toFixed(1)} ${sy(0).toFixed(1)} L ${sx(0).toFixed(1)} ${sy(0).toFixed(1)} Z`
      : '';

  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="w-full h-auto block"
      role="img"
      aria-label="Precision-Recall curve with random guessing baseline and active threshold point"
    >
      {ticks.map((t) => (
        <g key={t}>
          <line
            x1={pad.left}
            x2={width - pad.right}
            y1={sy(t)}
            y2={sy(t)}
            stroke={t === 0 ? '#cbd5e1' : '#e2e8f0'}
            strokeWidth="1"
          />
          <text
            x={pad.left - 8}
            y={sy(t) + 3.5}
            textAnchor="end"
            className="fill-[#64748b] text-[10px]"
            style={{ fontFamily: 'IBM Plex Mono, monospace' }}
          >
            {t.toFixed(2)}
          </text>
          <text
            x={sx(t)}
            y={height - 18}
            textAnchor="middle"
            className="fill-[#64748b] text-[10px]"
            style={{ fontFamily: 'IBM Plex Mono, monospace' }}
          >
            {t.toFixed(2)}
          </text>
        </g>
      ))}

      {/* Random guessing baseline */}
      <line
        x1={pad.left}
        x2={width - pad.right}
        y1={sy(baselineRate)}
        y2={sy(baselineRate)}
        stroke="#64748b"
        strokeDasharray="4 4"
        strokeWidth="1.2"
      />

      {/* Area fill */}
      {areaD && <path d={areaD} fill="#1e3a5f" opacity="0.08" />}

      {/* PR curve */}
      {pathD && <path d={pathD} fill="none" stroke="#1e3a5f" strokeWidth="2" strokeLinejoin="round" />}

      {/* Active threshold point */}
      <circle
        cx={sx(activeRecall)}
        cy={sy(activePrecision)}
        r="5"
        fill="#c83232"
        stroke="#ffffff"
        strokeWidth="2"
      />

      <text x={pad.left + plotW / 2} y={height - 3} textAnchor="middle" className="fill-[#475569] text-[10.5px]">
        Recall
      </text>
      <text
        x={12}
        y={pad.top + plotH / 2}
        textAnchor="middle"
        transform={`rotate(-90 12 ${pad.top + plotH / 2})`}
        className="fill-[#475569] text-[10.5px]"
      >
        Precision
      </text>
    </svg>
  );
}

export function ConfusionMatrixGrid({ cm }: { cm: ConfusionMatrix }) {
  const total = Math.max(1, cm.tn + cm.fp + cm.fn + cm.tp);
  const pct = (v: number) => `${((v / total) * 100).toFixed(2)}%`;

  return (
    <div className="grid grid-cols-[76px_1fr_1fr] gap-2 text-xs">
      <div />
      <div className="text-center font-medium text-ink-secondary pb-1">Pred. Genuine</div>
      <div className="text-center font-medium text-ink-secondary pb-1">Pred. Fraud</div>

      <div className="flex items-center justify-end pr-2 font-medium text-ink-secondary">Actual Genuine</div>
      <div className="rounded-md border border-slate-200 bg-[#1e3a5f] text-white p-3.5 text-center">
        <div className="font-mono tabular-nums text-lg font-semibold">{cm.tn.toLocaleString()}</div>
        <div className="text-[11px] text-slate-200 mt-0.5">True negative · {pct(cm.tn)}</div>
      </div>
      <div className="rounded-md border border-amber-200 bg-amber-50/70 text-ink p-3.5 text-center">
        <div className="font-mono tabular-nums text-lg font-semibold text-amber-900">{cm.fp.toLocaleString()}</div>
        <div className="text-[11px] text-amber-800 mt-0.5">False alarm · {pct(cm.fp)}</div>
      </div>

      <div className="flex items-center justify-end pr-2 font-medium text-ink-secondary">Actual Fraud</div>
      <div className="rounded-md border border-rose-200 bg-rose-50/70 text-ink p-3.5 text-center">
        <div className="font-mono tabular-nums text-lg font-semibold text-rose-900">{cm.fn.toLocaleString()}</div>
        <div className="text-[11px] text-rose-800 mt-0.5">Missed fraud · {pct(cm.fn)}</div>
      </div>
      <div className="rounded-md border border-emerald-200 bg-emerald-50/80 text-ink p-3.5 text-center">
        <div className="font-mono tabular-nums text-lg font-semibold text-emerald-900">{cm.tp.toLocaleString()}</div>
        <div className="text-[11px] text-emerald-800 mt-0.5">Caught fraud · {pct(cm.tp)}</div>
      </div>
    </div>
  );
}

export function ArchitecturePipelineSvg() {
  const nodes = [
    { x: 16, y: 20, w: 120, h: 46, title: 'Transaction Data', sub: '8 attributes' },
    { x: 164, y: 20, w: 120, h: 46, title: 'Pre-processing', sub: 'Stratified split' },
    { x: 312, y: 20, w: 120, h: 46, title: 'Fraud Model', sub: 'LR / RF / GB' },
    { x: 460, y: 20, w: 132, h: 46, title: 'Threshold Check', sub: 'Val F1 tuning' },
    { x: 460, y: 100, w: 132, h: 46, title: 'SHAP Explainer', sub: '256 subsets' },
    { x: 312, y: 100, w: 120, h: 46, title: 'Reason Report', sub: 'Log-odds phi' },
    { x: 164, y: 100, w: 120, h: 46, title: 'Fraud Analyst', sub: 'Review & log' },
  ];

  return (
    <svg
      viewBox="0 0 608 164"
      className="w-full h-auto block"
      role="img"
      aria-label="System architecture pipeline from transaction data to fraud analyst review"
    >
      <defs>
        <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
          <path d="M0,0 L8,3 L0,6 Z" fill="#64748b" />
        </marker>
      </defs>

      {/* Top row arrows */}
      <line x1="136" y1="43" x2="162" y2="43" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />
      <line x1="284" y1="43" x2="310" y2="43" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />
      <line x1="432" y1="43" x2="458" y2="43" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />
      {/* Down arrow */}
      <line x1="526" y1="66" x2="526" y2="98" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />
      {/* Bottom row right-to-left arrows */}
      <line x1="460" y1="123" x2="434" y2="123" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />
      <line x1="312" y1="123" x2="286" y2="123" stroke="#64748b" strokeWidth="1.4" markerEnd="url(#arrow)" />

      {nodes.map((n) => (
        <g key={n.title}>
          <rect
            x={n.x}
            y={n.y}
            width={n.w}
            height={n.h}
            rx="6"
            fill="#ffffff"
            stroke="#cbd5e1"
            strokeWidth="1.2"
          />
          <text
            x={n.x + n.w / 2}
            y={n.y + 20}
            textAnchor="middle"
            className="fill-[#0f172a] text-[11px] font-semibold"
          >
            {n.title}
          </text>
          <text
            x={n.x + n.w / 2}
            y={n.y + 36}
            textAnchor="middle"
            className="fill-[#64748b] text-[10px]"
            style={{ fontFamily: 'IBM Plex Mono, monospace' }}
          >
            {n.sub}
          </text>
        </g>
      ))}
    </svg>
  );
}
