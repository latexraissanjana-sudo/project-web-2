export type ModelId = 'logistic_regression' | 'random_forest' | 'gradient_boosting';

export type DecisionKind = 'confirm_fraud' | 'false_alarm' | 'escalate';

export type NavTab =
  | 'overview'
  | 'explain'
  | 'transactions'
  | 'decisions'
  | 'verification'
  | 'report';

export interface TransactionFeatures {
  amount: number;
  hour: number;
  dist_home_km: number;
  txn_last_24h: number;
  amt_to_avg: number;
  new_device: number;
  foreign: number;
  account_age_days: number;
}

export interface FeatureMeta {
  name: keyof TransactionFeatures;
  label: string;
  unit: string;
  type: 'float' | 'int' | 'binary';
  min: number;
  max: number;
  step: number;
  default: number;
  description: string;
}

export interface ConfusionMatrix {
  tn: number;
  fp: number;
  fn: number;
  tp: number;
}

export interface ThresholdRow {
  threshold: number;
  tp: number;
  fp: number;
  tn: number;
  fn: number;
  alerts: number;
  frauds_caught: number;
  total_frauds: number;
  precision: number;
  recall: number;
  f1: number;
  accuracy: number;
}

export interface PrPoint {
  recall: number;
  precision: number;
}

export interface ModelSummary {
  model_id: ModelId;
  name: string;
  description: string;
  threshold: number;
  val_roc_auc: number;
  val_pr_auc: number;
  roc_auc: number;
  pr_auc: number;
  precision: number;
  recall: number;
  f1: number;
  accuracy: number;
  confusion_matrix: ConfusionMatrix;
  alerts: number;
  frauds_caught: number;
  total_frauds: number;
  pr_curve: PrPoint[];
  threshold_table: ThresholdRow[];
}

export interface GlobalImportanceItem {
  feature: keyof TransactionFeatures;
  label: string;
  mean_abs_shap: number;
}

export interface OfflineReference {
  dataset: {
    total: number;
    frauds: number;
    fraud_rate: number;
    train: number;
    val: number;
    test: number;
    test_frauds: number;
  };
  selected_model: ModelId;
  models: Array<{
    model_id: ModelId;
    name: string;
    precision: number;
    recall: number;
    f1: number;
    roc_auc: number;
    pr_auc: number;
    threshold?: number;
    confusion_matrix?: ConfusionMatrix;
    accuracy?: number;
  }>;
  thresholds: Array<{
    threshold: number;
    alerts: number;
    frauds_caught: number;
    precision: number;
    recall: number;
  }>;
  fig_7_3: {
    score: number;
    base: number;
    output: number;
    threshold: number;
    counterfactual_score: number;
  };
}

export interface OverviewResponse {
  dataset: {
    total: number;
    frauds: number;
    fraud_rate: number;
    train_size: number;
    val_size: number;
    test_size: number;
    test_frauds: number;
    seed: number;
    n_features: number;
    subsets: number;
    startup_seconds: number;
  };
  features: FeatureMeta[];
  selected_model: ModelId;
  models: ModelSummary[];
  global_importance: Record<ModelId, GlobalImportanceItem[]>;
  offline_reference: OfflineReference;
}

export interface ThresholdResponse {
  model_id: ModelId;
  model_name: string;
  optimal_threshold: number;
  test: ThresholdRow;
  validation: ThresholdRow;
}

export interface Attribution {
  feature: keyof TransactionFeatures;
  label: string;
  unit: string;
  value: number;
  phi: number;
  abs_phi: number;
  direction: 'increases_risk' | 'decreases_risk';
}

export interface ScoreResponse {
  model_id: ModelId;
  model_name: string;
  features: TransactionFeatures;
  score: number;
  threshold: number;
  flagged: boolean;
  base_log_odds: number;
  output_log_odds: number;
  sum_phi: number;
  additivity_error: number;
  subsets_evaluated: number;
  background_size: number;
  latency_ms: number;
  attributions: Attribution[];
  counterfactual: {
    label: string;
    original_score: number;
    modified_score: number;
    delta: number;
    still_flagged: boolean;
    changed: boolean;
  };
}

export interface SampleCase {
  id: string;
  title: string;
  subtitle: string;
  tag: string;
  txn_id: string;
  expected_label: number;
  features: TransactionFeatures;
}

export interface TransactionRow {
  txn_id: string;
  score: number;
  flagged: boolean;
  is_fraud: number;
  outcome: 'true_positive' | 'false_positive' | 'false_negative' | 'true_negative';
  features: TransactionFeatures;
}

export interface TransactionsResponse {
  model_id: ModelId;
  threshold: number;
  filter: string;
  total: number;
  offset: number;
  limit: number;
  rows: TransactionRow[];
}

export interface TestCaseResult {
  id: number;
  name: string;
  expected: string;
  actual: string;
  status: 'pass' | 'fail';
  report_actual: string;
}

export interface TestSuiteResponse {
  model_id: ModelId;
  model_name: string;
  ran_at: string;
  passed: number;
  total: number;
  tests: TestCaseResult[];
}

export interface AnalystDecision {
  id: string;
  txn_id: string;
  model_id: ModelId;
  model_name: string;
  score: number;
  threshold: number;
  flagged: boolean;
  decision: DecisionKind;
  note: string;
  features: TransactionFeatures;
  recorded_at: string;
}

export interface DecisionsResponse {
  counts: {
    total: number;
    confirm_fraud: number;
    false_alarm: number;
    escalate: number;
  };
  decisions: AnalystDecision[];
}
