from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict


class RuleTriggerDetail(BaseModel):
    rule_code: str
    rule_name: str
    impact: float
    description: str


class FactorDetail(BaseModel):
    feature: str
    impact: str  # LOW, MEDIUM, HIGH, CRITICAL
    description: str


class RiskAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    transaction_id: str
    risk_score: float = Field(..., ge=0, le=100)
    risk_tier: str  # LOW, MEDIUM, HIGH, CRITICAL
    ml_probability: float = Field(..., ge=0, le=1)
    recommendation: str  # ALLOW, CHALLENGE_OTP, BLOCK
    triggered_rules: List[RuleTriggerDetail] = []
    top_factors: List[FactorDetail] = []
    assessed_at: datetime


class SimulationResultResponse(BaseModel):
    transaction: Dict[str, Any]
    risk_assessment: RiskAssessmentResponse
