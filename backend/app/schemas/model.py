from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict


class ModelVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_tag: str
    algorithm_name: str
    description: Optional[str] = None
    training_dataset_size: int
    fraud_ratio: float
    metrics: Dict[str, Any]
    hyperparameters: Dict[str, Any]
    feature_list: List[str]
    is_active: bool
    created_at: datetime


class ModelComparisonItem(BaseModel):
    model_name: str
    threshold: float
    roc_auc: float
    pr_auc: float
    brier_score: Optional[float] = None
    recall: float
    precision: float
    f1_score: float
    latency_ms_per_txn: Optional[float] = None
    confusion_matrix: List[List[int]]


class ModelComparisonResponse(BaseModel):
    timestamp: str
    dataset_size: int
    test_size: int
    fraud_ratio: float
    models: List[ModelComparisonItem]
    active_production_model: str
    baseline_model: str


class FeatureManifestResponse(BaseModel):
    version: str
    total_features: int
    numerical_features_count: int
    categorical_features_count: int
    numerical_features: List[str]
    categorical_features: List[str]
    all_features: List[str]
    features: List[Dict[str, Any]]
    isolation_guarantee: str


class RetrainResponse(BaseModel):
    message: str
    task_status: str
    target_version: str


class WindowInfo(BaseModel):
    start: str
    end: str
    total_records: int
    fraud_count: Optional[int] = None
    fraud_ratio: Optional[float] = None


class ValidationMetricsInfo(BaseModel):
    labels_available: bool = True
    label_source: str
    evaluated_on: str
    roc_auc: float
    pr_auc: float
    recall: float
    precision: float
    f1_score: float
    brier_score: Optional[float] = None
    confusion_matrix: List[List[int]]


class LiveLabelStatusInfo(BaseModel):
    labels_available: bool = False
    status: str
    unavailable_metrics: List[str]
    unavailability_explanation: str


class ScoreDistributionItem(BaseModel):
    range_label: str
    tier: str
    count: int
    percentage: float


class VolumeTrendPoint(BaseModel):
    time_label: str
    total_txns: int
    flagged_txns: int
    flagged_rate_pct: float


class DataQualityCategory(BaseModel):
    count: int
    status: str
    description: str


class DataQualityTelemetry(BaseModel):
    total_records_checked: int
    clean_records: int
    failed_records: int
    pass_rate_pct: float
    categories: Dict[str, DataQualityCategory]


class FeatureDriftItem(BaseModel):
    feature: str
    baseline_mean: float
    baseline_std: float
    recent_mean: float
    recent_std: float
    z_shift: float
    drift_status: str
    direction: str


class ModelMonitoringSummaryResponse(BaseModel):
    active_model_version: str
    feature_manifest_version: str
    algorithm_name: str
    is_demo_mode: bool
    demo_disclaimer: str
    split_strategy: str
    training_window: WindowInfo
    evaluation_window: WindowInfo
    offline_validation_metrics: ValidationMetricsInfo
    live_production_label_status: LiveLabelStatusInfo
    score_distribution: List[ScoreDistributionItem]
    recent_volume_and_flagged_rate: Dict[str, Any]
    data_quality_telemetry: DataQualityTelemetry
    feature_drift: List[FeatureDriftItem]
