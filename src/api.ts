import type {
  AnalystDecision,
  DecisionKind,
  DecisionsResponse,
  ModelId,
  OverviewResponse,
  SampleCase,
  ScoreResponse,
  TestSuiteResponse,
  ThresholdResponse,
  TransactionFeatures,
  TransactionsResponse,
} from './types';

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(init?.headers || {}),
    },
  });

  let data: unknown;
  try {
    data = await res.json();
  } catch {
    throw new Error(`Unexpected response from server (${res.status})`);
  }

  if (!res.ok) {
    const errMsg =
      typeof data === 'object' && data !== null && 'error' in data
        ? String((data as { error: unknown }).error)
        : `Request failed (${res.status})`;
    const err = new Error(errMsg) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }
  return data as T;
}

export function fetchHealth(): Promise<{ status: string; selected_model?: ModelId; startup_seconds?: number }> {
  return requestJson('/api/health');
}

export function fetchOverview(): Promise<OverviewResponse> {
  return requestJson('/api/overview');
}

export function fetchThresholdMetrics(modelId: ModelId, threshold: number): Promise<ThresholdResponse> {
  const params = new URLSearchParams({
    modelId,
    threshold: threshold.toFixed(3),
  });
  return requestJson(`/api/threshold?${params.toString()}`);
}

export function fetchSampleCases(): Promise<{ cases: SampleCase[] }> {
  return requestJson('/api/sample-cases');
}

export function scoreTransaction(
  features: TransactionFeatures,
  modelId: ModelId,
): Promise<ScoreResponse> {
  return requestJson('/api/score', {
    method: 'POST',
    body: JSON.stringify({ modelId, features }),
  });
}

export function fetchTransactions(params: {
  modelId: ModelId;
  filter: string;
  search: string;
  limit: number;
  offset: number;
}): Promise<TransactionsResponse> {
  const qs = new URLSearchParams({
    modelId: params.modelId,
    filter: params.filter,
    search: params.search,
    limit: String(params.limit),
    offset: String(params.offset),
  });
  return requestJson(`/api/transactions?${qs.toString()}`);
}

export function runTestSuite(): Promise<TestSuiteResponse> {
  return requestJson('/api/run-tests', { method: 'POST', body: JSON.stringify({}) });
}

export function fetchDecisions(): Promise<DecisionsResponse> {
  return requestJson('/api/decisions');
}

export function recordDecision(payload: {
  txn_id: string;
  model_id: ModelId;
  score: number;
  decision: DecisionKind;
  note: string;
  features: TransactionFeatures;
}): Promise<AnalystDecision> {
  return requestJson('/api/decisions', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
