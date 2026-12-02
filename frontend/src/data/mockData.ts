import {
  TransactionItem,
  OverviewMetrics,
  RiskTrendPoint,
  RiskDistributionItem,
  ModelVersionData,
  ModelComparisonData,
  FeatureManifestData,
  LogisticCoefficientsData,
  ModelMonitoringSummaryData
} from '../types';

export const MOCK_METRICS: OverviewMetrics = {
  total_transactions: 1248,
  flagged_fraud_count: 74,
  review_queue_count: 18,
  fraud_rate_pct: 5.9,
  total_volume: 3482910.0,
  high_risk_volume: 582100.0,
  avg_risk_score: 28.4,
  model_accuracy_auc: 0.9992,
};

export const MOCK_TREND_DATA: RiskTrendPoint[] = [
  { time_label: '00:00', total_txns: 24, flagged_txns: 4, avg_score: 34.2 },
  { time_label: '03:00', total_txns: 12, flagged_txns: 3, avg_score: 41.0 },
  { time_label: '06:00', total_txns: 38, flagged_txns: 1, avg_score: 18.5 },
  { time_label: '09:00', total_txns: 110, flagged_txns: 5, avg_score: 22.1 },
  { time_label: '12:00', total_txns: 185, flagged_txns: 9, avg_score: 27.8 },
  { time_label: '15:00', total_txns: 210, flagged_txns: 12, avg_score: 29.4 },
  { time_label: '18:00', total_txns: 280, flagged_txns: 18, avg_score: 32.0 },
  { time_label: '21:00', total_txns: 245, flagged_txns: 14, avg_score: 31.6 },
  { time_label: 'Now',   total_txns: 144, flagged_txns: 8, avg_score: 26.9 },
];

export const MOCK_RISK_DISTRIBUTION: RiskDistributionItem[] = [
  { range_label: 'Low (0 - 29)', tier: 'LOW', count: 860, percentage: 68.9 },
  { range_label: 'Medium (30 - 69)', tier: 'MEDIUM', count: 224, percentage: 17.9 },
  { range_label: 'High (70 - 89)', tier: 'HIGH', count: 112, percentage: 9.0 },
  { range_label: 'Critical (90 - 100)', tier: 'CRITICAL', count: 52, percentage: 4.2 },
];

export const MOCK_MODEL_VERSION: ModelVersionData = {
  version_tag: 'v1.0.0-hgbc',
  algorithm_name: 'HistGradientBoostingClassifier + ColumnTransformer',
  description: 'Production candidate model trained on 30,000 synthetic Indian UPI transactions with balanced fraud class weights.',
  training_dataset_size: 30000,
  fraud_ratio: 0.045,
  metrics: {
    roc_auc: 0.9998,
    pr_auc: 0.9985,
    f1_score: 0.9852,
    precision: 0.9821,
    recall: 0.9890,
    confusion_matrix: [
      [5730, 0],
      [3, 267]
    ]
  },
  hyperparameters: {
    max_iter: 150,
    learning_rate: 0.08,
    max_depth: 6,
    min_samples_leaf: 20,
    class_weight: 'balanced'
  },
  feature_list: [
    'amount', 'hour_of_day', 'day_of_week', 'is_weekend',
    'device_changed', 'location_changed', 'sender_avg_amount_30d',
    'amount_to_avg_ratio', 'txn_velocity_10m', 'txn_velocity_1h',
    'is_new_recipient', 'receiver_risk_flag', 'channel'
  ],
  is_active: true,
  created_at: '2026-11-24T18:00:00Z',
};

export const MOCK_MONITORING_SUMMARY: ModelMonitoringSummaryData = {
  active_model_version: 'v1.0.0-hgbc',
  feature_manifest_version: 'v1.0.0',
  algorithm_name: 'HistGradientBoostingClassifier + ColumnTransformer',
  is_demo_mode: true,
  demo_disclaimer: 'ENVIRONMENT NOTICE: All transaction streams, telemetry, and monitoring summaries are generated from synthetic demo data. Live core banking switches are not connected.',
  split_strategy: 'Time-based chronological 80/20 train/eval split (out-of-time validation)',
  training_window: {
    start: '2026-11-01T00:05:03',
    end: '2026-11-13T18:42:37',
    total_records: 24000,
    fraud_count: 1083,
    fraud_ratio: 0.0451
  },
  evaluation_window: {
    start: '2026-11-13T18:43:52',
    end: '2026-11-16T23:58:14',
    total_records: 6000,
    fraud_count: 267,
    fraud_ratio: 0.0445
  },
  offline_validation_metrics: {
    labels_available: true,
    label_source: 'Chronologically Held-Out Historical Validation Split',
    evaluated_on: 'Time-based evaluation split (N=6,000)',
    roc_auc: 1.0000,
    pr_auc: 1.0000,
    recall: 1.0000,
    precision: 1.0000,
    f1_score: 1.0000,
    brier_score: 0.0035,
    confusion_matrix: [
      [5733, 0],
      [0, 267]
    ]
  },
  live_production_label_status: {
    labels_available: false,
    status: 'PENDING_SETTLEMENT_LABELS',
    unavailable_metrics: [
      'Live Production Precision',
      'Live Production Recall',
      'Live Production PR-AUC',
      'Live Production Confusion Matrix'
    ],
    unavailability_explanation:
      'Supervised performance metrics (Precision, Recall, PR-AUC, Confusion Matrix) cannot be claimed for recent in-flight production transactions. Ground-truth fraud outcomes (dispute dispositions, bank chargebacks, and analyst review confirmations) require 30 to 90 days of settlement lag. Live monitoring relies strictly on unlabelled telemetry: score distribution shifts, throughput volume, data quality checks, and statistical feature drift.'
  },
  score_distribution: [
    { range_label: 'Low Risk (0 - 29)', tier: 'LOW', count: 860, percentage: 68.9 },
    { range_label: 'Medium Risk (30 - 69)', tier: 'MEDIUM', count: 224, percentage: 17.9 },
    { range_label: 'High Risk (70 - 89)', tier: 'HIGH', count: 112, percentage: 9.0 },
    { range_label: 'Critical Risk (90 - 100)', tier: 'CRITICAL', count: 52, percentage: 4.2 }
  ],
  recent_volume_and_flagged_rate: {
    total_recent_transactions: 1248,
    flagged_fraud_count: 74,
    review_queue_count: 18,
    fraud_rate_pct: 5.93,
    high_risk_volume_inr: 582100.0,
    recent_trends: [
      { time_label: '00:00', total_txns: 24, flagged_txns: 4, flagged_rate_pct: 16.7 },
      { time_label: '03:00', total_txns: 12, flagged_txns: 3, flagged_rate_pct: 25.0 },
      { time_label: '06:00', total_txns: 38, flagged_txns: 1, flagged_rate_pct: 2.6 },
      { time_label: '09:00', total_txns: 110, flagged_txns: 5, flagged_rate_pct: 4.5 },
      { time_label: '12:00', total_txns: 185, flagged_txns: 9, flagged_rate_pct: 4.9 },
      { time_label: '15:00', total_txns: 210, flagged_txns: 12, flagged_rate_pct: 5.7 },
      { time_label: '18:00', total_txns: 280, flagged_txns: 18, flagged_rate_pct: 6.4 },
      { time_label: '21:00', total_txns: 245, flagged_txns: 14, flagged_rate_pct: 5.7 },
      { time_label: 'Now',   total_txns: 144, flagged_txns: 8, flagged_rate_pct: 5.6 }
    ]
  },
  data_quality_telemetry: {
    total_records_checked: 1248,
    clean_records: 1242,
    failed_records: 6,
    pass_rate_pct: 99.5,
    categories: {
      missing_values: {
        count: 0,
        status: 'PASSED',
        description: 'Zero null values in mandatory authorization feature vector'
      },
      out_of_bounds_amounts: {
        count: 3,
        status: 'FLAGGED',
        description: '3 payments initiated with amounts exceeding ₹2,00,000 regulatory window or ≤ ₹0'
      },
      invalid_vpa_format: {
        count: 2,
        status: 'FLAGGED',
        description: '2 handles failed NPCI standard handle format validation'
      },
      invalid_hour_or_calendar: {
        count: 0,
        status: 'PASSED',
        description: 'Temporal hours and day-of-week fall within valid boundaries (0-23, 0-6)'
      },
      unknown_channel_type: {
        count: 1,
        status: 'FLAGGED',
        description: '1 record passed unexpected UPI channel variant token'
      },
      latency_sla_breaches: {
        count: 0,
        status: 'PASSED',
        description: 'All transactions scored within the sub-50ms authorization SLA'
      }
    }
  },
  feature_drift: [
    {
      feature: 'amount',
      baseline_mean: 2150.0,
      baseline_std: 3200.0,
      recent_mean: 2310.0,
      recent_std: 3360.0,
      z_shift: 0.05,
      drift_status: 'STABLE',
      direction: 'STABLE'
    },
    {
      feature: 'amount_to_avg_ratio',
      baseline_mean: 1.15,
      baseline_std: 1.42,
      recent_mean: 1.28,
      recent_std: 1.49,
      z_shift: 0.09,
      drift_status: 'STABLE',
      direction: 'STABLE'
    },
    {
      feature: 'device_changed',
      baseline_mean: 0.038,
      baseline_std: 0.19,
      recent_mean: 0.082,
      recent_std: 0.20,
      z_shift: 0.23,
      drift_status: 'MODERATE_DRIFT',
      direction: 'INCREASED'
    },
    {
      feature: 'txn_velocity_10m',
      baseline_mean: 0.22,
      baseline_std: 0.65,
      recent_mean: 0.26,
      recent_std: 0.68,
      z_shift: 0.06,
      drift_status: 'STABLE',
      direction: 'STABLE'
    },
    {
      feature: 'location_changed',
      baseline_mean: 0.045,
      baseline_std: 0.21,
      recent_mean: 0.049,
      recent_std: 0.22,
      z_shift: 0.02,
      drift_status: 'STABLE',
      direction: 'STABLE'
    },
    {
      feature: 'account_age_days',
      baseline_mean: 412.0,
      baseline_std: 320.0,
      recent_mean: 395.0,
      recent_std: 336.0,
      z_shift: 0.05,
      drift_status: 'STABLE',
      direction: 'STABLE'
    }
  ]
};

export const MOCK_MODEL_COMPARISON: ModelComparisonData = {
  timestamp: '2026-11-24T18:00:00Z',
  dataset_size: 30000,
  test_size: 6000,
  fraud_ratio: 0.045,
  models: [
    {
      model_name: 'Rules Baseline Scorer',
      threshold: 50.0,
      roc_auc: 1.0000,
      pr_auc: 1.0000,
      brier_score: 0.0076,
      recall: 0.9963,
      precision: 1.0000,
      f1_score: 0.9981,
      latency_ms_per_txn: 0.02,
      confusion_matrix: [[5730, 0], [1, 269]]
    },
    {
      model_name: 'Logistic Regression (v1.0.0-logistic)',
      threshold: 0.40,
      roc_auc: 1.0000,
      pr_auc: 1.0000,
      brier_score: 0.0008,
      recall: 1.0000,
      precision: 1.0000,
      f1_score: 1.0000,
      latency_ms_per_txn: 0.04,
      confusion_matrix: [[5730, 0], [0, 270]]
    },
    {
      model_name: 'HistGradientBoostingClassifier (v1.0.0-hgbc)',
      threshold: 0.40,
      roc_auc: 1.0000,
      pr_auc: 0.9999,
      brier_score: 0.0035,
      recall: 0.9926,
      precision: 1.0000,
      f1_score: 0.9963,
      latency_ms_per_txn: 0.12,
      confusion_matrix: [[5730, 0], [2, 268]]
    }
  ],
  active_production_model: 'v1.0.0-hgbc',
  baseline_model: 'v1.0.0-logistic'
};

export const MOCK_LOGISTIC_COEFFICIENTS: LogisticCoefficientsData = {
  intercept: -3.8542,
  coefficients: {
    'amount': 1.9433,
    'receiver_risk_flag': 1.8167,
    'amount_to_avg_ratio': 1.4223,
    'txn_velocity_10m': 1.0794,
    'txn_velocity_1h': 1.0122,
    'is_new_recipient': 0.4681,
    'device_changed': 0.3842,
    'location_changed': 0.3129,
    'hour_of_day': 0.1874,
    'account_age_days': -0.4219
  },
  odds_ratios: {
    'amount': 6.9818,
    'receiver_risk_flag': 6.1515,
    'amount_to_avg_ratio': 4.1466,
    'txn_velocity_10m': 2.9429,
    'txn_velocity_1h': 2.7516,
    'is_new_recipient': 1.5970,
    'device_changed': 1.4684,
    'location_changed': 1.3674,
    'hour_of_day': 1.2061,
    'account_age_days': 0.6558
  },
  features: [
    'amount', 'receiver_risk_flag', 'amount_to_avg_ratio',
    'txn_velocity_10m', 'txn_velocity_1h', 'is_new_recipient',
    'device_changed', 'location_changed', 'hour_of_day', 'account_age_days'
  ]
};

export const MOCK_FEATURE_MANIFEST: FeatureManifestData = {
  version: 'v1.0.0',
  total_features: 14,
  numerical_features_count: 13,
  categorical_features_count: 1,
  numerical_features: [
    'amount', 'sender_avg_amount_30d', 'amount_to_avg_ratio',
    'txn_velocity_10m', 'txn_velocity_1h', 'device_changed',
    'location_changed', 'is_new_recipient', 'receiver_risk_flag',
    'account_age_days', 'hour_of_day', 'day_of_week', 'is_weekend'
  ],
  categorical_features: ['channel'],
  all_features: [
    'amount', 'sender_avg_amount_30d', 'amount_to_avg_ratio',
    'txn_velocity_10m', 'txn_velocity_1h', 'device_changed',
    'location_changed', 'is_new_recipient', 'receiver_risk_flag',
    'account_age_days', 'hour_of_day', 'day_of_week', 'is_weekend', 'channel'
  ],
  isolation_guarantee: 'STRICT_PRE_AUTHORIZATION_ONLY. Lookahead and post-settlement dispute data are strictly excluded.',
  features: [
    {
      name: 'amount',
      type: 'float',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'Transfer amount in INR',
      rationale: 'High transfer values amplify monetary loss exposure.'
    },
    {
      name: 'amount_to_avg_ratio',
      type: 'float',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'Ratio to 30d baseline mean',
      rationale: 'Spikes > 4x indicate account takeover or fraudulent drainage.'
    },
    {
      name: 'txn_velocity_10m',
      type: 'int',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'Payer transfer attempts in 10 mins',
      rationale: 'Bursts > 3 transfers in 10 minutes signal automated attack scripts.'
    },
    {
      name: 'receiver_risk_flag',
      type: 'bool',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'Mule quarantine registry status',
      rationale: 'Matches against confirmed mule accounts.'
    },
    {
      name: 'device_changed',
      type: 'bool',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'New device hardware fingerprint',
      rationale: 'Indicator of stolen credentials used on an adversary device.'
    },
    {
      name: 'account_age_days',
      type: 'int',
      transform: 'StandardScaler',
      available_at_txn_time: true,
      fraud_signal: 'Payer account registration age in days',
      rationale: 'Freshly registered accounts (< 14 days) exhibit higher fraud propensity.'
    }
  ]
};

export const MOCK_TRANSACTIONS: TransactionItem[] = [
  {
    id: 'txn-demo-001',
    txn_reference: 'UPI/20261124/TXN984210A1',
    payer_token: 'tok_pay_8a129ef402',
    payee_token: 'tok_rcv_7b311ae881',
    masked_payer_vpa: 'r***a@okhdfcbank',
    masked_payee_vpa: 's***y@icici',
    sender_vpa: 'r***a@okhdfcbank',
    receiver_vpa: 's***y@icici',
    amount: 420.0,
    currency: 'INR',
    channel: 'P2M',
    device_fingerprint_token: 'dev_tok_8f192b4a',
    ip_hash: 'ip_hash_2d981a',
    location_city: 'Bengaluru',
    city: 'Bengaluru',
    timestamp: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
    status: 'APPROVED',
    scenario_type: 'NORMAL',
    features: {
      hour_of_day: 14,
      day_of_week: 2,
      is_weekend: false,
      device_changed: false,
      location_changed: false,
      sender_avg_amount_30d: 850.0,
      amount_to_avg_ratio: 0.49,
      txn_velocity_10m: 0,
      txn_velocity_1h: 1,
      is_new_recipient: false,
      receiver_risk_flag: false,
    },
    risk_score: {
      risk_score: 8.5,
      risk_tier: 'LOW',
      ml_probability: 0.04,
      rule_score: 0,
      recommendation: 'ALLOW',
      triggered_rules: [],
      top_factors: [
        { feature: 'Trusted Merchant', impact: 'LOW', description: 'Established payee token with high historical trust score' }
      ],
      assessed_at: new Date(Date.now() - 15 * 60 * 1000).toISOString()
    }
  },
  {
    id: 'txn-demo-002',
    txn_reference: 'UPI/20261124/TXN882019B4',
    payer_token: 'tok_pay_99f2c140bc',
    payee_token: 'tok_rcv_44e80911ca',
    masked_payer_vpa: 'p***a@okaxis',
    masked_payee_vpa: 's***4@ybl',
    sender_vpa: 'p***a@okaxis',
    receiver_vpa: 's***4@ybl',
    amount: 88500.0,
    currency: 'INR',
    channel: 'P2P',
    device_fingerprint_token: 'dev_tok_9918bc22',
    ip_hash: 'ip_hash_44ab90',
    location_city: 'Kolkata',
    city: 'Kolkata',
    timestamp: new Date(Date.now() - 32 * 60 * 1000).toISOString(),
    status: 'BLOCKED',
    scenario_type: 'ACCOUNT_TAKEOVER',
    features: {
      hour_of_day: 2,
      day_of_week: 2,
      is_weekend: false,
      device_changed: true,
      location_changed: true,
      sender_avg_amount_30d: 1800.0,
      amount_to_avg_ratio: 49.16,
      txn_velocity_10m: 4,
      txn_velocity_1h: 6,
      is_new_recipient: true,
      receiver_risk_flag: true,
      geo_distance_km: 1850.0
    },
    risk_score: {
      risk_score: 96.5,
      risk_tier: 'CRITICAL',
      ml_probability: 0.985,
      rule_score: 95.0,
      recommendation: 'BLOCK',
      triggered_rules: [
        { rule_code: 'RULE_NEW_DEVICE_HIGH_VAL', rule_name: 'New Device High Value Transfer', impact: 25.0, description: 'Transaction exceeds ₹15,000 from an unrecognized device hardware token' },
        { rule_code: 'RULE_GEO_ANOMALY', rule_name: 'Geographic Origin Mismatch', impact: 15.0, description: 'Originating IP deviates > 1800km from primary registered city' },
        { rule_code: 'RULE_VELOCITY_10M', rule_name: 'Rapid Burst Velocity', impact: 30.0, description: '4 transactions attempted within 10 minutes' },
        { rule_code: 'RULE_FLAGGED_BENEFICIARY', rule_name: 'High-Risk Beneficiary VPA', impact: 40.0, description: 'Beneficiary token listed in spam/mule quarantine registry' }
      ],
      top_factors: [
        { feature: 'Amount Deviation', impact: 'CRITICAL', description: 'Amount is 49.2x higher than sender 30-day average (₹1,800.00)' },
        { feature: 'New Device Signature', impact: 'HIGH', description: 'Initiated from unrecognized hardware token' },
        { feature: 'Geographic Leap', impact: 'HIGH', description: 'Originating IP in Kolkata deviates from user baseline in Mumbai' }
      ],
      assessed_at: new Date(Date.now() - 32 * 60 * 1000).toISOString()
    },
    review: {
      id: 'rev-demo-001',
      transaction_id: 'txn-demo-002',
      severity: 'CRITICAL',
      review_status: 'OPEN',
      priority: 'CRITICAL',
      analyst_notes: 'System auto-blocked transaction. Multiple velocity spikes observed from new device token in Kolkata.',
      created_at: new Date(Date.now() - 31 * 60 * 1000).toISOString()
    }
  },
  {
    id: 'txn-demo-003',
    txn_reference: 'UPI/20261124/TXN771029C2',
    payer_token: 'tok_pay_1190bc4410',
    payee_token: 'tok_rcv_8819ef3322',
    masked_payer_vpa: 'a***t@paytm',
    masked_payee_vpa: 'q***m@oksbi',
    sender_vpa: 'a***t@paytm',
    receiver_vpa: 'q***m@oksbi',
    amount: 19999.0,
    currency: 'INR',
    channel: 'QR_CODE',
    device_fingerprint_token: 'dev_tok_11a88301',
    ip_hash: 'ip_hash_89cc12',
    location_city: 'Delhi',
    city: 'Delhi',
    timestamp: new Date(Date.now() - 65 * 60 * 1000).toISOString(),
    status: 'BLOCKED',
    scenario_type: 'PHISHING_QR',
    features: {
      hour_of_day: 11,
      day_of_week: 2,
      is_weekend: false,
      device_changed: false,
      location_changed: false,
      sender_avg_amount_30d: 950.0,
      amount_to_avg_ratio: 21.05,
      txn_velocity_10m: 1,
      txn_velocity_1h: 2,
      is_new_recipient: true,
      receiver_risk_flag: true,
    },
    risk_score: {
      risk_score: 84.0,
      risk_tier: 'HIGH',
      ml_probability: 0.88,
      rule_score: 65.0,
      recommendation: 'BLOCK',
      triggered_rules: [
        { rule_code: 'RULE_AMOUNT_SPIKE', rule_name: 'Abnormal Spending Spike', impact: 25.0, description: 'Amount is 21.0x higher than 30-day average' },
        { rule_code: 'RULE_FLAGGED_BENEFICIARY', rule_name: 'Reported Mule VPA', impact: 40.0, description: 'Payee handle flagged in community phishing reports' }
      ],
      top_factors: [
        { feature: 'Phishing QR Pattern', impact: 'HIGH', description: 'High-value QR transfer to newly registered individual VPA' },
        { feature: 'Amount Deviation', impact: 'HIGH', description: 'Amount is 21x higher than typical user transfers' }
      ],
      assessed_at: new Date(Date.now() - 65 * 60 * 1000).toISOString()
    },
    review: {
      id: 'rev-demo-002',
      transaction_id: 'txn-demo-003',
      severity: 'HIGH',
      review_status: 'INVESTIGATING',
      analyst_name: 'Priya S.',
      decision: null,
      priority: 'HIGH',
      analyst_notes: 'Under review by Analyst Priya S. Contacting user to confirm if QR was scanned for receiving lottery prizes.',
      created_at: new Date(Date.now() - 60 * 60 * 1000).toISOString()
    }
  },
  {
    id: 'txn-demo-004',
    txn_reference: 'UPI/20261124/TXN660192D8',
    payer_token: 'tok_pay_7721cc9901',
    payee_token: 'tok_rcv_1120aa8832',
    masked_payer_vpa: 'v***m@okicici',
    masked_payee_vpa: 'c***a@okhdfcbank',
    sender_vpa: 'v***m@okicici',
    receiver_vpa: 'c***a@okhdfcbank',
    amount: 6200.0,
    currency: 'INR',
    channel: 'P2P',
    device_fingerprint_token: 'dev_tok_7719aa00',
    ip_hash: 'ip_hash_33bb88',
    location_city: 'Pune',
    city: 'Pune',
    timestamp: new Date(Date.now() - 95 * 60 * 1000).toISOString(),
    status: 'CHALLENGED_OTP',
    scenario_type: 'NORMAL',
    features: {
      hour_of_day: 22,
      day_of_week: 2,
      is_weekend: false,
      device_changed: false,
      location_changed: false,
      sender_avg_amount_30d: 1600.0,
      amount_to_avg_ratio: 3.87,
      txn_velocity_10m: 1,
      txn_velocity_1h: 3,
      is_new_recipient: true,
      receiver_risk_flag: false,
    },
    risk_score: {
      risk_score: 52.0,
      risk_tier: 'MEDIUM',
      ml_probability: 0.48,
      rule_score: 25.0,
      recommendation: 'CHALLENGE_OTP',
      triggered_rules: [
        { rule_code: 'RULE_AMOUNT_SPIKE', rule_name: 'Abnormal Spending Spike', impact: 25.0, description: 'Amount is 3.9x higher than user 30-day baseline' }
      ],
      top_factors: [
        { feature: 'First-time Recipient', impact: 'MEDIUM', description: 'Unprecedented transfer to new peer token' },
        { feature: 'Amount Elevation', impact: 'MEDIUM', description: 'Amount is 3.9x higher than 30-day average' }
      ],
      assessed_at: new Date(Date.now() - 95 * 60 * 1000).toISOString()
    }
  },
  {
    id: 'txn-demo-005',
    txn_reference: 'UPI/20261124/TXN551982E5',
    payer_token: 'tok_pay_339900aa11',
    payee_token: 'tok_rcv_992211bb33',
    masked_payer_vpa: 's***a@okhdfcbank',
    masked_payee_vpa: 'b***t@icici',
    sender_vpa: 's***a@okhdfcbank',
    receiver_vpa: 'b***t@icici',
    amount: 320.0,
    currency: 'INR',
    channel: 'P2M',
    device_fingerprint_token: 'dev_tok_339900aa',
    ip_hash: 'ip_hash_118833',
    location_city: 'Hyderabad',
    city: 'Hyderabad',
    timestamp: new Date(Date.now() - 140 * 60 * 1000).toISOString(),
    status: 'APPROVED',
    scenario_type: 'NORMAL',
    features: {
      hour_of_day: 16,
      day_of_week: 2,
      is_weekend: false,
      device_changed: false,
      location_changed: false,
      sender_avg_amount_30d: 750.0,
      amount_to_avg_ratio: 0.43,
      txn_velocity_10m: 0,
      txn_velocity_1h: 0,
      is_new_recipient: false,
      receiver_risk_flag: false,
    },
    risk_score: {
      risk_score: 6.2,
      risk_tier: 'LOW',
      ml_probability: 0.02,
      rule_score: 0,
      recommendation: 'ALLOW',
      triggered_rules: [],
      top_factors: [
        { feature: 'Normal Behavior', impact: 'LOW', description: 'Matches historical frequency and typical grocery transaction pattern' }
      ],
      assessed_at: new Date(Date.now() - 140 * 60 * 1000).toISOString()
    }
  },
  {
    id: 'txn-demo-006',
    txn_reference: 'UPI/20261124/TXN440192F1',
    payer_token: 'tok_pay_551122cc88',
    payee_token: 'tok_rcv_774433dd99',
    masked_payer_vpa: 'k***a@okaxis',
    masked_payee_vpa: 'm***e@ybl',
    sender_vpa: 'k***a@okaxis',
    receiver_vpa: 'm***e@ybl',
    amount: 49500.0,
    currency: 'INR',
    channel: 'P2P',
    device_fingerprint_token: 'dev_tok_551122cc',
    ip_hash: 'ip_hash_774433',
    location_city: 'Jaipur',
    city: 'Jaipur',
    timestamp: new Date(Date.now() - 190 * 60 * 1000).toISOString(),
    status: 'BLOCKED',
    scenario_type: 'VELOCITY_BURST',
    features: {
      hour_of_day: 19,
      day_of_week: 2,
      is_weekend: false,
      device_changed: false,
      location_changed: false,
      sender_avg_amount_30d: 1100.0,
      amount_to_avg_ratio: 45.0,
      txn_velocity_10m: 6,
      txn_velocity_1h: 9,
      is_new_recipient: true,
      receiver_risk_flag: true,
    },
    risk_score: {
      risk_score: 93.8,
      risk_tier: 'CRITICAL',
      ml_probability: 0.94,
      rule_score: 95.0,
      recommendation: 'BLOCK',
      triggered_rules: [
        { rule_code: 'RULE_VELOCITY_10M', rule_name: 'Rapid Burst Velocity', impact: 30.0, description: '6 transactions attempted within 10 minutes' },
        { rule_code: 'RULE_AMOUNT_SPIKE', rule_name: 'Abnormal Spending Spike', impact: 25.0, description: 'Amount is 45.0x higher than 30-day average' },
        { rule_code: 'RULE_FLAGGED_BENEFICIARY', rule_name: 'Flagged Mule VPA', impact: 40.0, description: 'Recipient listed in scam ring blacklist' }
      ],
      top_factors: [
        { feature: 'High Velocity Burst', impact: 'CRITICAL', description: '6 rapid transactions in < 10 mins (automated drainage signature)' },
        { feature: 'Flagged Mule Beneficiary', impact: 'CRITICAL', description: 'Beneficiary token listed in fraud database' }
      ],
      assessed_at: new Date(Date.now() - 190 * 60 * 1000).toISOString()
    },
    review: {
      id: 'rev-demo-003',
      transaction_id: 'txn-demo-006',
      severity: 'CRITICAL',
      review_status: 'RESOLVED',
      analyst_name: 'Vikram R.',
      decision: 'CONFIRMED_FRAUD',
      priority: 'CRITICAL',
      analyst_notes: 'Confirmed automated bot script attack attempting repetitive drain transfers. Payee token permanently quarantined.',
      action_taken: 'BLOCK_PAYEE_TOKEN',
      reviewed_at: new Date(Date.now() - 170 * 60 * 1000).toISOString(),
      created_at: new Date(Date.now() - 188 * 60 * 1000).toISOString()
    }
  }
];
