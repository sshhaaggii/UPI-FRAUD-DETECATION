export type RiskTier = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type TransactionStatus = 'APPROVED' | 'CHALLENGED_OTP' | 'BLOCKED' | 'SETTLED' | 'INITIATED';
export type ReviewStatus = 'OPEN' | 'INVESTIGATING' | 'RESOLVED' | 'CLOSED';
export type ReviewDecision = 'CONFIRMED_FRAUD' | 'LEGITIMATE' | 'INCONCLUSIVE' | 'FALSE_POSITIVE' | 'SUSPICIOUS_MONITOR' | 'WHITELISTED';
export type ChannelType = 'P2P' | 'P2M' | 'QR_CODE' | 'COLLECT_REQUEST';

export interface RuleTrigger {
  rule_code: string;
  rule_name: string;
  impact: number;
  description: string;
}

export interface ReasonCode {
  code: string;
  category: string;
  description: string;
  severity: string;
}

export interface RiskFactor {
  feature: string;
  impact: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  description: string;
}

export interface TransactionFeatureData {
  id?: string;
  transaction_id?: string;
  hour_of_day: number;
  day_of_week: number;
  is_weekend: boolean;
  device_changed: boolean;
  location_changed: boolean;
  sender_avg_amount_30d: number;
  amount_to_avg_ratio: number;
  txn_velocity_10m: number;
  txn_velocity_1h: number;
  is_new_recipient: boolean;
  receiver_risk_flag: boolean;
  geo_distance_km?: number;
}

export interface RiskScoreData {
  id?: string;
  transaction_id?: string;
  model_version_id?: string;
  risk_score: number;
  risk_tier: RiskTier;
  ml_probability: number;
  rule_score: number;
  recommendation: 'ALLOW' | 'CHALLENGE_OTP' | 'BLOCK';
  triggered_rules: RuleTrigger[];
  triggered_reason_codes?: ReasonCode[];
  top_factors: RiskFactor[];
  evaluation_latency_ms?: number;
  assessed_at: string;
}

export interface ReviewHistoryItem {
  timestamp: string;
  event_type: string;
  actor_id?: string | null;
  actor_username?: string | null;
  summary: string;
  details: Record<string, any>;
}

export interface AnalystReviewData {
  id: string;
  transaction_id: string;
  risk_score_id?: string | null;
  analyst_id?: string | null;
  analyst_name?: string | null;
  severity: RiskTier;
  review_status: ReviewStatus;
  decision?: ReviewDecision | string | null;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  analyst_notes?: string | null;
  action_taken?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  updated_at?: string;
  history?: ReviewHistoryItem[];
}

export interface AuditEventData {
  id: string;
  event_type: string;
  actor_type: string;
  actor_id?: string | null;
  entity_type?: string;
  entity_id?: string | null;
  event_data: Record<string, any>;
  timestamp: string;
}

export interface TransactionItem {
  id: string;
  txn_reference: string;
  payer_token: string;
  payee_token: string;
  masked_payer_vpa: string;
  masked_payee_vpa: string;
  sender_vpa?: string;
  receiver_vpa?: string;
  amount: number;
  currency: string;
  channel: ChannelType;
  device_fingerprint_token?: string;
  ip_hash?: string;
  location_city: string;
  city?: string;
  timestamp: string;
  status: TransactionStatus;
  scenario_type: string;

  // Joined records
  features?: TransactionFeatureData;
  risk_score?: RiskScoreData;
  review?: AnalystReviewData;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TransactionQueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  risk_tier?: string;
  status?: string;
  channel?: string;
  date_from?: string;
  date_to?: string;
  min_amount?: number;
  max_amount?: number;
  sort_by?: string;
}

export interface TransactionDetailData {
  transaction: TransactionItem;
  features?: TransactionFeatureData | null;
  risk_score?: RiskScoreData | null;
  reviews?: AnalystReviewData[];
  audit_events?: AuditEventData[];
}

export interface ScoreTransactionRequest {
  sender_vpa: string;
  receiver_vpa: string;
  amount: number;
  channel?: string;
  device_id?: string;
  ip_address?: string;
  city?: string;
  scenario_type?: string;
  device_changed?: boolean;
  location_changed?: boolean;
  is_new_recipient?: boolean;
  receiver_risk_flag?: boolean;
  sender_avg_amount_30d?: number;
  simulated_velocity_10m?: number;
  simulated_velocity_1h?: number;
}

export interface ScoreTransactionResponse {
  transaction: TransactionItem;
  risk_score: RiskScoreData;
  risk_assessment?: RiskScoreData; // Backward compatibility alias
}

export interface ReviewQueueItem {
  id: string;
  transaction_id: string;
  risk_score_id?: string | null;
  analyst_id?: string | null;
  analyst_name?: string | null;
  severity: RiskTier;
  review_status: ReviewStatus;
  decision?: ReviewDecision | string | null;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  analyst_notes?: string | null;
  action_taken?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  updated_at?: string;
  transaction_summary?: {
    txn_reference: string;
    amount: number;
    masked_payer_vpa: string;
    masked_payee_vpa: string;
    city: string;
    channel: string;
  } | null;
  risk_score_summary?: {
    risk_score: number;
    risk_tier: RiskTier;
    recommendation: string;
  } | null;
  history?: ReviewHistoryItem[];
}

export interface ReviewAssignPayload {
  analyst_id?: string;
  analyst_username?: string;
  notes?: string;
}

export interface SystemUserData {
  id: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface OfflineEvaluationItem {
  review_id: string;
  transaction_id: string;
  decision: string;
  ground_truth_label?: number | null;
  pre_auth_features: Record<string, any>;
  original_risk_score: number;
  original_risk_tier: string;
  reviewed_at?: string | null;
  analyst_name?: string | null;
}

export interface OfflineEvaluationData {
  total_cases: number;
  confirmed_fraud_count: number;
  legitimate_count: number;
  inconclusive_count: number;
  immutability_guarantee: string;
  cases: OfflineEvaluationItem[];
}

export interface ReviewDecisionPayload {
  decision: ReviewDecision | string;
  action_taken?: string;
  analyst_notes: string;
}

export interface OverviewMetrics {
  total_transactions: number;
  flagged_fraud_count: number;
  review_queue_count: number;
  fraud_rate_pct: number;
  total_volume: number;
  high_risk_volume: number;
  avg_risk_score: number;
  model_accuracy_auc: number;
}

export interface RiskTrendPoint {
  time_label: string;
  total_txns: number;
  flagged_txns: number;
  avg_score: number;
}

export interface RiskDistributionItem {
  range_label: string;
  tier: RiskTier;
  count: number;
  percentage: number;
}

export interface ChannelBreakdownItem {
  channel: string;
  total_count: number;
  flagged_count: number;
  flagged_percentage: number;
}

export interface DashboardSummaryData {
  total_transactions: number;
  flagged_fraud_count: number;
  review_queue_pending_count: number;
  fraud_rate_pct: number;
  total_volume_inr: number;
  high_risk_volume_inr: number;
  avg_risk_score: number;
  model_accuracy_auc: number;
  risk_distribution: RiskDistributionItem[];
  channel_breakdown: ChannelBreakdownItem[];
  recent_trends: RiskTrendPoint[];
}

export interface ModelVersionData {
  version_tag: string;
  algorithm_name: string;
  description: string;
  training_dataset_size: number;
  fraud_ratio: number;
  metrics: {
    roc_auc: number;
    pr_auc?: number;
    f1_score?: number;
    precision?: number;
    recall?: number;
    brier_score?: number;
    confusion_matrix?: number[][];
    [key: string]: any;
  };
  hyperparameters: Record<string, any>;
  feature_list: string[];
  is_active: boolean;
  created_at: string;
}

export interface ModelComparisonItem {
  model_name: string;
  threshold: number;
  roc_auc: number;
  pr_auc: number;
  brier_score?: number;
  recall: number;
  precision: number;
  f1_score: number;
  latency_ms_per_txn?: number;
  confusion_matrix: number[][];
}

export interface ModelComparisonData {
  timestamp: string;
  dataset_size: number;
  test_size: number;
  fraud_ratio: number;
  models: ModelComparisonItem[];
  active_production_model: string;
  baseline_model: string;
}

export interface FeatureManifestItem {
  name: string;
  type: string;
  transform: string;
  available_at_txn_time: boolean;
  fraud_signal: string;
  rationale: string;
}

export interface FeatureManifestData {
  version: string;
  total_features: number;
  numerical_features_count: number;
  categorical_features_count: number;
  numerical_features: string[];
  categorical_features: string[];
  all_features: string[];
  features: FeatureManifestItem[];
  isolation_guarantee: string;
}

export interface LogisticCoefficientsData {
  intercept: number;
  coefficients: Record<string, number>;
  odds_ratios: Record<string, number>;
  scaler_mean?: Record<string, number>;
  scaler_scale?: Record<string, number>;
  features: string[];
}

export interface WindowInfo {
  start: string;
  end: string;
  total_records: number;
  fraud_count?: number;
  fraud_ratio?: number;
}

export interface ValidationMetricsInfo {
  labels_available: boolean;
  label_source: string;
  evaluated_on: string;
  roc_auc: number;
  pr_auc: number;
  recall: number;
  precision: number;
  f1_score: number;
  brier_score?: number;
  confusion_matrix: number[][];
}

export interface LiveLabelStatusInfo {
  labels_available: boolean;
  status: string;
  unavailable_metrics: string[];
  unavailability_explanation: string;
}

export interface ScoreDistributionItem {
  range_label: string;
  tier: string;
  count: number;
  percentage: number;
}

export interface DataQualityCategory {
  count: number;
  status: string;
  description: string;
}

export interface DataQualityTelemetry {
  total_records_checked: number;
  clean_records: number;
  failed_records: number;
  pass_rate_pct: number;
  categories: Record<string, DataQualityCategory>;
}

export interface FeatureDriftItem {
  feature: string;
  baseline_mean: number;
  baseline_std: number;
  recent_mean: number;
  recent_std: number;
  z_shift: number;
  drift_status: 'STABLE' | 'MODERATE_DRIFT' | 'HIGH_DRIFT';
  direction: 'STABLE' | 'INCREASED' | 'DECREASED';
}

export interface ModelMonitoringSummaryData {
  active_model_version: string;
  feature_manifest_version: string;
  algorithm_name: string;
  is_demo_mode: boolean;
  demo_disclaimer: string;
  split_strategy: string;
  training_window: WindowInfo;
  evaluation_window: WindowInfo;
  offline_validation_metrics: ValidationMetricsInfo;
  live_production_label_status: LiveLabelStatusInfo;
  score_distribution: ScoreDistributionItem[];
  recent_volume_and_flagged_rate: {
    total_recent_transactions: number;
    flagged_fraud_count: number;
    review_queue_count?: number;
    fraud_rate_pct: number;
    high_risk_volume_inr?: number;
    recent_trends: Array<{
      time_label: string;
      total_txns: number;
      flagged_txns: number;
      flagged_rate_pct: number;
    }>;
  };
  data_quality_telemetry: DataQualityTelemetry;
  feature_drift: FeatureDriftItem[];
}


