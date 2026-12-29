import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  BookOpen,
  ClipboardCheck,
  FileSearch,
  List,
  Loader2,
  Menu,
  ShieldCheck,
  X,
} from 'lucide-react';
import { fetchDecisions, fetchHealth, fetchOverview, fetchSampleCases } from './api';
import { DecisionsView } from './components/DecisionsView';
import { ExplainView } from './components/ExplainView';
import { OverviewView } from './components/OverviewView';
import { ReportView } from './components/ReportView';
import { TransactionsView } from './components/TransactionsView';
import { VerificationView } from './components/VerificationView';
import type {
  DecisionsResponse,
  ModelId,
  NavTab,
  OverviewResponse,
  SampleCase,
  TransactionFeatures,
} from './types';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: typeof Activity }> = [
  { id: 'overview', label: 'Overview', icon: Activity },
  { id: 'explain', label: 'Score & Explain', icon: FileSearch },
  { id: 'transactions', label: 'Transactions', icon: List },
  { id: 'decisions', label: 'Decision Log', icon: ClipboardCheck },
  { id: 'verification', label: 'Verification', icon: ShieldCheck },
  { id: 'report', label: 'Report & Ethics', icon: BookOpen },
];

const TAB_TITLES: Record<NavTab, string> = {
  overview: 'Overview',
  explain: 'Score & Explain',
  transactions: 'Transactions',
  decisions: 'Decision Log',
  verification: 'Verification',
  report: 'Report & Ethics',
};

export default function App() {
  const [tab, setTab] = useState<NavTab>('overview');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [bootMessage, setBootMessage] = useState('Starting Python ML backend...');
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [sampleCases, setSampleCases] = useState<SampleCase[]>([]);
  const [decisions, setDecisions] = useState<DecisionsResponse>({
    counts: { total: 0, confirm_fraud: 0, false_alarm: 0, escalate: 0 },
    decisions: [],
  });
  const [bootError, setBootError] = useState<string | null>(null);

  const [activeModelId, setActiveModelId] = useState<ModelId>('gradient_boosting');
  const [inspectTarget, setInspectTarget] = useState<{
    txn_id: string;
    features: TransactionFeatures;
  } | null>(null);

  const refreshDecisions = useCallback(() => {
    fetchDecisions()
      .then((d) => setDecisions(d))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let cancelled = false;
    let attempt = 0;

    async function bootstrap() {
      while (!cancelled) {
        try {
          attempt += 1;
          if (attempt > 1) {
            setBootMessage('Training models on 40,000 synthetic transactions...');
          }
          await fetchHealth();
          const [ov, sc, dec] = await Promise.all([
            fetchOverview(),
            fetchSampleCases(),
            fetchDecisions(),
          ]);
          if (cancelled) return;
          setOverview(ov);
          setActiveModelId(ov.selected_model);
          setSampleCases(sc.cases);
          setDecisions(dec);
          setBootError(null);
          return;
        } catch (err) {
          const status =
            typeof err === 'object' && err !== null && 'status' in err
              ? Number((err as { status?: number }).status)
              : 0;
          if (status === 503 || attempt < 40) {
            await new Promise((r) => setTimeout(r, 1000));
            continue;
          }
          if (!cancelled) {
            setBootError(err instanceof Error ? err.message : 'Unable to reach ML backend.');
          }
          return;
        }
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  function navigate(nextTab: NavTab) {
    setTab(nextTab);
    setMobileMenuOpen(false);
  }

  function handleInspectTransaction(txn: { txn_id: string; features: TransactionFeatures }) {
    setInspectTarget(txn);
    navigate('explain');
  }

  const sidebarContent = (
    <div className="flex flex-col h-full bg-surface border-r border-line">
      <div className="px-5 h-14 flex items-center border-b border-line">
        <button
          onClick={() => navigate('overview')}
          className="text-left font-display text-[15px] font-bold tracking-tight text-ink whitespace-nowrap shrink-0 cursor-pointer"
        >
          XAI Fraud Workbench
        </button>
      </div>

      <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto" aria-label="Primary navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => navigate(item.id)}
              className={`w-full flex items-center justify-between gap-2.5 px-3 py-2 text-[13px] rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                active
                  ? 'bg-slate-100 text-ink font-semibold'
                  : 'text-ink-secondary hover:text-ink hover:bg-slate-50 font-medium'
              }`}
            >
              <span className="flex items-center gap-2.5 min-w-0">
                <Icon className="h-4 w-4 shrink-0 text-ink-muted" />
                <span className="truncate">{item.label}</span>
              </span>
              {item.id === 'decisions' && decisions.counts.total > 0 && (
                <span className="font-mono tabular-nums text-[11px] text-ink-muted">
                  {decisions.counts.total}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-line text-[11px] text-ink-muted leading-relaxed space-y-2">
        <div>
          <div className="font-medium text-ink-secondary">Synthetic research dataset</div>
          <div>RIT Hassan · Dept. of ISE</div>
          <div>Exact 256-subset Shapley</div>
        </div>
        <div className="flex flex-col gap-1">
          <a
            href="/assets/XAI_Fraud_Detection_Teacher_Demo_Script.pdf"
            download="XAI_Fraud_Detection_Teacher_Demo_Script.pdf"
            className="inline-block text-accent font-medium hover:underline"
          >
            Teacher Demo Script (PDF)
          </a>
          <a
            href="/assets/XAI_Fraud_Detection_User_Guide.pdf"
            download="XAI_Fraud_Detection_User_Guide.pdf"
            className="inline-block text-ink-secondary hover:text-ink hover:underline"
          >
            Download User Guide (PDF)
          </a>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas text-ink flex">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block w-60 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/30"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative w-64 max-w-[80vw] h-full z-10">
            <button
              onClick={() => setMobileMenuOpen(false)}
              aria-label="Close navigation"
              className="absolute top-3 right-3 p-1.5 text-ink-secondary hover:text-ink cursor-pointer z-20"
            >
              <X className="h-4 w-4" />
            </button>
            {sidebarContent}
          </div>
        </div>
      )}

      {/* Main workspace column */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Clean single-row header */}
        <header className="h-14 bg-surface border-b border-line px-4 lg:px-8 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation"
              className="lg:hidden p-1.5 -ml-1 text-ink-secondary hover:text-ink cursor-pointer"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-xs text-ink-muted whitespace-nowrap truncate">
              <span className="hidden sm:inline">Explainable AI</span>
              <span className="hidden sm:inline" aria-hidden="true">/</span>
              <span className="text-sm font-medium text-ink">{TAB_TITLES[tab]}</span>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            {overview && (
              <span className="hidden md:inline text-xs font-mono tabular-nums text-ink-muted whitespace-nowrap">
                {overview.models.find((m) => m.model_id === activeModelId)?.name}
              </span>
            )}
            <button
              onClick={() => navigate('explain')}
              className="px-3.5 py-1.5 text-xs font-medium text-white bg-accent rounded-md hover:bg-accent-hover transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              Score Transaction
            </button>
          </div>
        </header>

        {/* Main content viewport */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1320px] w-full mx-auto">
          {bootError ? (
            <div className="bg-surface border border-rose-200 rounded-lg p-8 text-center space-y-2 max-w-lg mx-auto mt-12">
              <h2 className="text-base font-semibold text-ink">Unable to connect to ML backend</h2>
              <p className="text-xs text-ink-secondary">{bootError}</p>
            </div>
          ) : !overview ? (
            <div className="bg-surface border border-line rounded-lg p-12 text-center space-y-3 max-w-lg mx-auto mt-16">
              <Loader2 className="h-6 w-6 animate-spin text-accent mx-auto" />
              <div className="text-sm font-semibold text-ink">Preparing fraud detection models</div>
              <p className="text-xs text-ink-secondary">{bootMessage}</p>
              <p className="text-[11px] text-ink-muted">
                First-time boot trains Logistic Regression, Random Forest, and Gradient Boosting in Python 3.11 and
                precomputes global Shapley values (~15–20 seconds).
              </p>
            </div>
          ) : (
            <>
              {tab === 'overview' && (
                <OverviewView
                  overview={overview}
                  activeModelId={activeModelId}
                  onSelectModel={setActiveModelId}
                  onOpenExplain={() => navigate('explain')}
                />
              )}
              {tab === 'explain' && (
                <ExplainView
                  overview={overview}
                  activeModelId={activeModelId}
                  onSelectModel={setActiveModelId}
                  sampleCases={sampleCases}
                  initialTransaction={inspectTarget}
                  onDecisionSaved={refreshDecisions}
                />
              )}
              {tab === 'transactions' && (
                <TransactionsView
                  overview={overview}
                  activeModelId={activeModelId}
                  onSelectModel={setActiveModelId}
                  onInspectTransaction={handleInspectTransaction}
                />
              )}
              {tab === 'decisions' && (
                <DecisionsView
                  data={decisions}
                  onInspectTransaction={handleInspectTransaction}
                  onGoExplain={() => navigate('explain')}
                />
              )}
              {tab === 'verification' && <VerificationView />}
              {tab === 'report' && <ReportView overview={overview} />}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
