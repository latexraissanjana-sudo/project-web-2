import { FileText } from 'lucide-react';
import type { OverviewResponse } from '../types';
import { ArchitecturePipelineSvg } from './Charts';

interface ReportViewProps {
  overview: OverviewResponse;
}

const PDF_PATH = '/assets/aistudio/XAI_Fraud_Detection_Report_v3_updated_code_ea5075e7.pdf';
const GUIDE_PDF_PATH = '/assets/XAI_Fraud_Detection_User_Guide.pdf';
const DEMO_PDF_PATH = '/assets/XAI_Fraud_Detection_Teacher_Demo_Script.pdf';

export function ReportView({ overview }: ReportViewProps) {
  const ref = overview.offline_reference;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Methodology & Report Reference</h1>
          <p className="text-sm text-ink-secondary mt-1">
            Architecture, exact Shapley formulation, offline scikit-learn benchmark tables, and ethical considerations
            from the project report.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start">
          <a
            href={DEMO_PDF_PATH}
            download="XAI_Fraud_Detection_Teacher_Demo_Script.pdf"
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium text-white bg-accent rounded-lg hover:bg-accent-hover transition-colors whitespace-nowrap shrink-0"
          >
            <FileText className="h-3.5 w-3.5" />
            Teacher Demo Script (PDF)
          </a>
          <a
            href={GUIDE_PDF_PATH}
            download="XAI_Fraud_Detection_User_Guide.pdf"
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium border border-line bg-surface rounded-lg text-ink hover:bg-slate-50 whitespace-nowrap shrink-0"
          >
            <FileText className="h-3.5 w-3.5 text-accent" />
            Simple Guide (PDF)
          </a>
          <a
            href={PDF_PATH}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium border border-line bg-surface rounded-lg text-ink hover:bg-slate-50 whitespace-nowrap shrink-0"
          >
            <FileText className="h-3.5 w-3.5 text-accent" />
            Original Report
          </a>
        </div>
      </div>

      {/* System Architecture Pipeline */}
      <section className="bg-surface border border-line rounded-lg p-5 space-y-3">
        <div>
          <h2 className="text-base font-semibold text-ink">System Architecture (Fig. 4.1)</h2>
          <p className="text-xs text-ink-muted mt-0.5">
            Node.js Express 4 gateway (port 3000) proxying REST requests to the pure Python 3.11 ML engine (port 5001)
          </p>
        </div>
        <ArchitecturePipelineSvg />
      </section>

      {/* Shapley Formulation & Attributes */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
        <section className="lg:col-span-5 bg-surface border border-line rounded-lg p-5 space-y-3">
          <h2 className="text-base font-semibold text-ink">Exact Coalition Shapley Formula</h2>
          <div className="p-4 bg-slate-50 border border-slate-200/80 rounded-md font-mono text-xs text-ink leading-relaxed overflow-x-auto">
            φ<sub>j</sub> = ∑<sub>S ⊆ N \ {'{j}'}</sub> [ |S|! · (n − |S| − 1)! / n! ]
            <br />
            &nbsp;&nbsp;&nbsp;&nbsp;× [ v(S ∪ {'{j}'}) − v(S) ]
          </div>
          <p className="text-xs text-ink-secondary leading-relaxed">
            With n = 8 attributes, all 2<sup>8</sup> = 256 subsets are evaluated exactly. The value function v(S)
            computes the mean log-odds output over the background sample (100 rows for Logistic Regression, 50 rows for
            tree ensembles). Attributions satisfy exact additivity: f(x) = base + ∑ φ<sub>j</sub>.
          </p>
          <p className="text-xs text-ink-muted leading-relaxed">
            SHAP is chosen over LIME because its additive attributions are deterministic and do not fluctuate with
            random local perturbation samples.
          </p>
        </section>

        <section className="lg:col-span-7 bg-surface border border-line rounded-lg p-5 space-y-3">
          <h2 className="text-base font-semibold text-ink">Transaction Attributes (Table 4.1)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-ink-muted border-b border-line">
                  <th className="py-1.5 text-left font-medium">Attribute</th>
                  <th className="py-1.5 text-left font-medium">Type</th>
                  <th className="py-1.5 text-left font-medium">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {overview.features.map((f) => (
                  <tr key={f.name}>
                    <td className="py-1.5 font-mono text-ink">{f.name}</td>
                    <td className="py-1.5 text-ink-muted capitalize">{f.type}</td>
                    <td className="py-1.5 text-ink-secondary">{f.description}</td>
                  </tr>
                ))}
                <tr>
                  <td className="py-1.5 font-mono text-ink">is_fraud</td>
                  <td className="py-1.5 text-ink-muted">Binary</td>
                  <td className="py-1.5 text-ink-secondary">Target label (1 = fraudulent, 0 = genuine)</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>

      {/* Offline scikit-learn Report Reference */}
      <section className="bg-surface border border-line rounded-lg p-5 space-y-4">
        <div>
          <h2 className="text-base font-semibold text-ink">Offline scikit-learn Report Reference (Chapter 7)</h2>
          <p className="text-xs text-ink-muted mt-0.5">
            Recorded from the original offline HistGradientBoostingClassifier run ({ref.dataset.frauds} frauds of{' '}
            {ref.dataset.total.toLocaleString()}, {(ref.dataset.fraud_rate * 100).toFixed(2)}%). The live dashboard
            runs a zero-dependency pure Python 3.11 engine, so exact thresholds and log-odds differ slightly.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="overflow-x-auto">
            <div className="text-xs font-medium text-ink mb-2">Table 7.1 — Model performance on test set</div>
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-ink-muted border-b border-line">
                  <th className="py-1.5 text-left font-medium">Model</th>
                  <th className="py-1.5 text-right font-medium">P</th>
                  <th className="py-1.5 text-right font-medium">R</th>
                  <th className="py-1.5 text-right font-medium">F1</th>
                  <th className="py-1.5 text-right font-medium">ROC</th>
                  <th className="py-1.5 text-right font-medium">PR-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {ref.models.map((m) => (
                  <tr key={m.model_id}>
                    <td className="py-1.5 text-ink">{m.name}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{m.precision.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{m.recall.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{m.f1.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{m.roc_auc.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{m.pr_auc.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="overflow-x-auto">
            <div className="text-xs font-medium text-ink mb-2">Table 7.2 — Threshold effect (Gradient Boosting)</div>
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
                {ref.thresholds.map((t) => (
                  <tr key={t.threshold}>
                    <td className="py-1.5 font-mono tabular-nums text-ink">{t.threshold.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{t.alerts}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{t.frauds_caught}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{t.precision.toFixed(3)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{t.recall.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Ethical Considerations & Academic Credit */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="bg-surface border border-line rounded-lg p-5 space-y-2.5">
          <h2 className="text-base font-semibold text-ink">Ethical Considerations (§7.7)</h2>
          <ul className="space-y-2 text-xs text-ink-secondary leading-relaxed">
            <li>
              <strong className="text-ink">Bias:</strong> Attributes such as distance from home may act as proxies for
              sensitive demographics, requiring error-rate audits across customer groups.
            </li>
            <li>
              <strong className="text-ink">Privacy:</strong> Only the eight scoring attributes are processed; personal
              identifiers are excluded from model inputs.
            </li>
            <li>
              <strong className="text-ink">Over-trust:</strong> A crisp chart can make an incorrect alert appear
              convincing. Explanations describe model behavior, not causal proof of fraud.
            </li>
            <li>
              <strong className="text-ink">Security:</strong> Exposing granular risk thresholds outside internal review
              teams can help adversaries evade detection.
            </li>
          </ul>
        </section>

        <section className="bg-surface border border-line rounded-lg p-5 space-y-3">
          <h2 className="text-base font-semibold text-ink">Project Team & Institution</h2>
          <div className="text-xs text-ink-secondary leading-relaxed">
            Department of Information Science and Engineering
            <br />
            <span className="font-medium text-ink">Rajeev Institute of Technology, Hassan – 573201</span>
            <br />
            Visvesvaraya Technological University, Belagavi · 2026–27
          </div>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs pt-2 border-t border-line">
            <div className="text-ink">Anusha BN</div>
            <div className="font-mono text-ink-muted text-right">4RA25IS400</div>
            <div className="text-ink">Prarthana KM</div>
            <div className="font-mono text-ink-muted text-right">4RA24IS029</div>
            <div className="text-ink">Pruthvi</div>
            <div className="font-mono text-ink-muted text-right">4RA24IS033</div>
            <div className="text-ink">Sanjana CM</div>
            <div className="font-mono text-ink-muted text-right">4RA24IS039</div>
          </div>
          <div className="text-xs text-ink-muted pt-2 border-t border-line">
            Guided by <span className="text-ink font-medium">Mrs. Deepa R</span>, BE, M.Tech., Dept. of ISE
          </div>
        </section>
      </div>

      <p className="text-xs text-ink-muted">
        Note: All transactions in this prototype are synthetically generated. Results demonstrate model explainability
        workflows and do not indicate performance on real banking transactions.
      </p>
    </div>
  );
}
