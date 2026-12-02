import {
  TransactionItem,
  PaginatedResponse,
  TransactionQueryParams,
  TransactionDetailData,
  ScoreTransactionRequest,
  ScoreTransactionResponse,
  ReviewQueueItem,
  ReviewDecisionPayload,
  DashboardSummaryData,
  OverviewMetrics,
  RiskTrendPoint,
  RiskDistributionItem,
  ModelVersionData,
  ModelComparisonData,
  FeatureManifestData,
  LogisticCoefficientsData,
  ReviewAssignPayload,
  ReviewHistoryItem,
  SystemUserData,
  OfflineEvaluationData,
  ModelMonitoringSummaryData
} from '../types';

const API_BASE = '/api/v1';

export class ApiError extends Error {
  code: string;
  status: number;
  details?: any;

  constructor(code: string, message: string, status: number, details?: any) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

// In-memory token cache for authenticated requests (e.g., analyst actions, retrain)
let cachedAuthToken: string | null = null;

async function getOrFetchAuthToken(): Promise<string> {
  if (cachedAuthToken) return cachedAuthToken;

  try {
    const res = await fetch(`${API_BASE}/auth/dev-login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'analyst.priya' })
    });
    if (res.ok) {
      const data = await res.json();
      if (data.access_token) {
        cachedAuthToken = data.access_token;
        return cachedAuthToken as string;
      }
    }
  } catch {
    // If auth call fails, proceed without token; server will respond with 401 if required
  }
  return '';
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  requireAuth = false
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  if (requireAuth) {
    const token = await getOrFetchAuthToken();
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers
    });
  } catch (networkErr: any) {
    throw new ApiError(
      'CONNECTION_REFUSED',
      `Unable to connect to UPI risk engine at ${API_BASE}. Ensure the FastAPI server is running.`,
      0,
      networkErr
    );
  }

  if (!response.ok) {
    let errorJson: any = null;
    try {
      errorJson = await response.json();
    } catch {
      // response body was not JSON
    }

    const code = errorJson?.error?.code || `HTTP_${response.status}`;
    const message =
      errorJson?.error?.message ||
      (Array.isArray(errorJson?.detail) ? errorJson.detail[0]?.msg : errorJson?.detail) ||
      `Request failed with status ${response.status} (${response.statusText})`;
    const details = errorJson?.error?.details || errorJson?.detail;

    throw new ApiError(code, message, response.status, details);
  }

  return response.json() as Promise<T>;
}

export const api = {
  /**
   * Executive Dashboard Summary: KPIs, risk tiers, channel breakdown, and trend points.
   */
  async getDashboardSummary(): Promise<DashboardSummaryData> {
    return request<DashboardSummaryData>('/dashboard/summary');
  },

  /**
   * Backward-compatibility wrapper for OverviewMetrics.
   */
  async getOverviewMetrics(): Promise<OverviewMetrics> {
    const summary = await this.getDashboardSummary();
    return {
      total_transactions: summary.total_transactions,
      flagged_fraud_count: summary.flagged_fraud_count,
      review_queue_count: summary.review_queue_pending_count,
      fraud_rate_pct: summary.fraud_rate_pct,
      total_volume: summary.total_volume_inr,
      high_risk_volume: summary.high_risk_volume_inr,
      avg_risk_score: summary.avg_risk_score,
      model_accuracy_auc: summary.model_accuracy_auc
    };
  },

  async getRiskTrends(): Promise<RiskTrendPoint[]> {
    const summary = await this.getDashboardSummary();
    return summary.recent_trends;
  },

  async getRiskDistribution(): Promise<RiskDistributionItem[]> {
    const summary = await this.getDashboardSummary();
    return summary.risk_distribution;
  },

  /**
   * Transactions Table: Query transactions with multi-field search, filters, sorting, and pagination.
   */
  async getTransactions(
    params: TransactionQueryParams = {}
  ): Promise<PaginatedResponse<TransactionItem>> {
    const query = new URLSearchParams();
    if (params.page !== undefined) query.set('page', String(params.page));
    if (params.page_size !== undefined) query.set('page_size', String(params.page_size));
    if (params.search) query.set('search', params.search.trim());
    if (params.risk_tier && params.risk_tier !== 'ALL') query.set('risk_tier', params.risk_tier);
    if (params.status && params.status !== 'ALL') query.set('status', params.status);
    if (params.channel && params.channel !== 'ALL') query.set('channel', params.channel);
    if (params.date_from) query.set('date_from', params.date_from);
    if (params.date_to) query.set('date_to', params.date_to);
    if (params.min_amount !== undefined) query.set('min_amount', String(params.min_amount));
    if (params.max_amount !== undefined) query.set('max_amount', String(params.max_amount));
    if (params.sort_by) query.set('sort_by', params.sort_by);

    const queryString = query.toString();
    const endpoint = queryString ? `/transactions?${queryString}` : '/transactions';
    return request<PaginatedResponse<TransactionItem>>(endpoint);
  },

  /**
   * Transaction Detail: Comprehensive transaction record, separated features, scores, reviews, and audit events.
   */
  async getTransactionById(id: string): Promise<TransactionDetailData> {
    const res = await request<any>(`/transactions/${encodeURIComponent(id)}`);
    return {
      transaction: res.transaction,
      features: res.features,
      risk_score: res.risk_score,
      reviews: res.reviews || [],
      audit_events: res.audit_events || []
    };
  },

  /**
   * Score a Single Transaction: Real-time risk evaluation with separated entities & stable reason codes.
   */
  async scoreTransaction(payload: ScoreTransactionRequest): Promise<ScoreTransactionResponse> {
    const res = await request<any>('/transactions/score', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
    return {
      transaction: res.transaction,
      risk_score: res.risk_score,
      risk_assessment: res.risk_score // compatibility alias
    };
  },

  /**
   * Backward-compatibility alias for simulator
   */
  async simulateTransaction(payload: ScoreTransactionRequest): Promise<ScoreTransactionResponse> {
    return this.scoreTransaction(payload);
  },

  /**
   * Analyst Review Queue: Triage queue of flagged high/critical risk transactions.
   */
  async getReviewQueue(params: {
    review_status?: string;
    priority?: string;
    severity?: string;
    limit?: number;
  } = {}): Promise<ReviewQueueItem[]> {
    const query = new URLSearchParams();
    if (params.review_status && params.review_status !== 'ALL') query.set('review_status', params.review_status);
    if (params.priority && params.priority !== 'ALL') query.set('priority', params.priority);
    if (params.severity && params.severity !== 'ALL') query.set('severity', params.severity);
    if (params.limit) query.set('limit', String(params.limit));

    const queryString = query.toString();
    const endpoint = queryString ? `/reviews/queue?${queryString}` : '/reviews/queue';
    return request<ReviewQueueItem[]>(endpoint, {}, true);
  },

  /**
   * Submit Analyst Review Decision: Records determination (CONFIRMED_FRAUD, FALSE_POSITIVE, WHITELISTED),
   * updates review case status to RESOLVED, and logs immutable audit trail.
   */
  async submitReviewDecision(
    reviewIdOrTxnId: string,
    payload: ReviewDecisionPayload
  ): Promise<{ review: ReviewQueueItem; message: string }> {
    return request<{ review: ReviewQueueItem; message: string }>(
      `/reviews/${encodeURIComponent(reviewIdOrTxnId)}/decision`,
      {
        method: 'POST',
        body: JSON.stringify(payload)
      },
      true
    );
  },

  /**
   * Claim Review Case: Assigns the transaction case to the logged-in analyst and sets status to INVESTIGATING.
   */
  async claimReview(reviewIdOrTxnId: string): Promise<{ review: ReviewQueueItem; message: string }> {
    return request<{ review: ReviewQueueItem; message: string }>(
      `/reviews/${encodeURIComponent(reviewIdOrTxnId)}/claim`,
      { method: 'POST' },
      true
    );
  },

  /**
   * Assign Review Case: Assigns or delegates the case to a specified analyst.
   */
  async assignReview(
    reviewIdOrTxnId: string,
    payload: ReviewAssignPayload
  ): Promise<{ review: ReviewQueueItem; message: string }> {
    return request<{ review: ReviewQueueItem; message: string }>(
      `/reviews/${encodeURIComponent(reviewIdOrTxnId)}/assign`,
      {
        method: 'POST',
        body: JSON.stringify(payload)
      },
      true
    );
  },

  /**
   * Add Investigation Note: Appends an analyst comment and creates an immutable audit event.
   */
  async addReviewNote(reviewIdOrTxnId: string, notes: string): Promise<ReviewQueueItem> {
    return request<ReviewQueueItem>(
      `/reviews/${encodeURIComponent(reviewIdOrTxnId)}/notes`,
      {
        method: 'POST',
        body: JSON.stringify({ notes })
      },
      true
    );
  },

  /**
   * Case Event History: Retrieves all chronological audit events for a review case.
   */
  async getReviewHistory(
    reviewIdOrTxnId: string
  ): Promise<{ review_id: string; transaction_id: string; history: ReviewHistoryItem[] }> {
    return request<{ review_id: string; transaction_id: string; history: ReviewHistoryItem[] }>(
      `/reviews/${encodeURIComponent(reviewIdOrTxnId)}/history`,
      {},
      true
    );
  },

  /**
   * Export Offline Evaluation Dataset: Returns resolved review cases with pre-auth features and ground truth labels.
   */
  async getOfflineEvaluationDataset(): Promise<OfflineEvaluationData> {
    return request<OfflineEvaluationData>('/reviews/offline-evaluation', {}, true);
  },

  /**
   * System Users: Lists platform analysts, supervisors, and admins.
   */
  async getSystemUsers(): Promise<SystemUserData[]> {
    return request<SystemUserData[]>('/users', {}, true);
  },

  /**
   * Active Machine Learning Model: Metadata, scikit-learn algorithm, hyperparameters, and benchmark metrics.
   */
  async getActiveModel(): Promise<ModelVersionData> {
    return request<ModelVersionData>('/models/active');
  },

  /**
   * Operational Model Monitoring Summary:
   * Active model & feature version, time-based windows, offline validation metrics,
   * live label status explanation, score distribution, volume/flagged rate, data quality telemetry, and feature drift.
   */
  async getModelMonitoringSummary(): Promise<ModelMonitoringSummaryData> {
    return request<ModelMonitoringSummaryData>('/models/monitoring-summary');
  },

  /**
   * Multi-Model Benchmark Comparison: Comparative evaluation of Rules Baseline,
   * Interpretable Logistic Regression, and Tree Classifier (HistGradientBoosting).
   */
  async getModelComparison(): Promise<ModelComparisonData> {
    return request<ModelComparisonData>('/models/comparison');
  },

  /**
   * Versioned Pre-Authorization Feature Manifest: Documents all transaction-time signals.
   */
  async getFeatureManifest(): Promise<FeatureManifestData> {
    return request<FeatureManifestData>('/models/features');
  },

  /**
   * Logistic Regression Linear Weights and Odds Ratios: Explainability decomposition.
   */
  async getLogisticCoefficients(): Promise<LogisticCoefficientsData> {
    return request<LogisticCoefficientsData>('/models/coefficients');
  },

  /**
   * Backward-compatibility wrapper for monitoring
   */
  async getModelMonitoringData(): Promise<ModelVersionData> {
    return this.getActiveModel();
  },

  /**
   * Trigger Model Retraining: Asynchronously retrains model on synthetic data.
   */
  async retrainModel(): Promise<{ message: string; task_status: string; target_version: string }> {
    return request<{ message: string; task_status: string; target_version: string }>(
      '/models/retrain',
      { method: 'POST' },
      true
    );
  },

  /**
   * Batch CSV Import: Uploads CSV transaction file for background batch validation & risk scoring.
   */
  async batchImportCsv(file: File): Promise<{ job_id: string; filename: string; status: string; message: string }> {
    const formData = new FormData();
    formData.append('file', file);

    return request<{ job_id: string; filename: string; status: string; message: string }>(
      '/transactions/batch-import',
      {
        method: 'POST',
        body: formData
      }
    );
  },

  /**
   * Batch Import Job Status: Polls progress and error logs of batch job.
   */
  async getBatchJobStatus(jobId: string): Promise<any> {
    return request<any>(`/transactions/batch-import/${encodeURIComponent(jobId)}`);
  }
};
