from typing import List, Dict, Any
from pydantic import BaseModel


class OverviewMetricsResponse(BaseModel):
    total_transactions: int
    flagged_fraud_count: int
    fraud_rate_pct: float
    high_risk_volume: float
    total_volume: float
    open_alerts_count: int
    model_accuracy_auc: float


class RiskDistributionBin(BaseModel):
    range_label: str
    count: int
    tier: str


class TrendPoint(BaseModel):
    timestamp_label: str
    total_txns: int
    fraud_txns: int
    avg_risk_score: float
