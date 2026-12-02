from typing import List, Dict, Any
from pydantic import BaseModel


class RiskDistributionItem(BaseModel):
    range_label: str
    tier: str
    count: int
    percentage: float


class RiskTrendPoint(BaseModel):
    time_label: str
    total_txns: int
    flagged_txns: int
    avg_score: float


class DashboardSummaryResponse(BaseModel):
    total_transactions: int
    flagged_fraud_count: int
    review_queue_pending_count: int
    fraud_rate_pct: float
    total_volume_inr: float
    high_risk_volume_inr: float
    avg_risk_score: float
    model_accuracy_auc: float
    risk_distribution: List[RiskDistributionItem]
    channel_breakdown: List[Dict[str, Any]]
    recent_trends: List[RiskTrendPoint]
