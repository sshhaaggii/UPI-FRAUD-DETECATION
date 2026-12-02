from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ReviewDecisionRequest(BaseModel):
    decision: str = Field(
        ...,
        json_schema_extra={"example": "CONFIRMED_FRAUD"},
        description="One of CONFIRMED_FRAUD, LEGITIMATE, INCONCLUSIVE (or aliases FALSE_POSITIVE, WHITELISTED, SUSPICIOUS_MONITOR)"
    )
    action_taken: Optional[str] = Field(default="NONE", json_schema_extra={"example": "BLOCK_PAYEE_TOKEN"})
    analyst_notes: str = Field(..., min_length=3, json_schema_extra={"example": "Customer confirmed device was compromised; unauthorized transfer."})


class ReviewAssignRequest(BaseModel):
    analyst_id: Optional[str] = Field(default=None, description="UUID of target analyst user")
    analyst_username: Optional[str] = Field(default=None, description="Username of target analyst user")
    notes: Optional[str] = Field(default=None, description="Optional triage handoff notes")


class ReviewNoteRequest(BaseModel):
    notes: str = Field(..., min_length=2, description="Investigation notes to append to case")


class ReviewHistoryItem(BaseModel):
    timestamp: datetime
    event_type: str
    actor_id: Optional[str] = None
    actor_username: Optional[str] = None
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)


class ReviewDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: str
    risk_score_id: Optional[str] = None
    analyst_id: Optional[str] = None
    analyst_name: Optional[str] = None
    severity: str
    review_status: str
    decision: Optional[str] = None
    priority: str
    analyst_notes: Optional[str] = None
    action_taken: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    transaction_summary: Optional[Dict[str, Any]] = None
    risk_score_summary: Optional[Dict[str, Any]] = None
    history: Optional[List[ReviewHistoryItem]] = None


class ReviewClaimResponse(BaseModel):
    review: ReviewDetailResponse
    message: str


class ReviewAssignResponse(BaseModel):
    review: ReviewDetailResponse
    message: str


class ReviewDecisionResponse(BaseModel):
    review: ReviewDetailResponse
    message: str


class ReviewHistoryResponse(BaseModel):
    review_id: str
    transaction_id: str
    history: List[ReviewHistoryItem]


class OfflineEvaluationItem(BaseModel):
    review_id: str
    transaction_id: str
    decision: str
    ground_truth_label: Optional[int] = Field(
        None,
        description="Binary label for evaluation: 1 = CONFIRMED_FRAUD, 0 = LEGITIMATE/FALSE_POSITIVE, None = INCONCLUSIVE"
    )
    pre_auth_features: Dict[str, Any]
    original_risk_score: float
    original_risk_tier: str
    reviewed_at: Optional[datetime] = None
    analyst_name: Optional[str] = None


class OfflineEvaluationResponse(BaseModel):
    total_cases: int
    confirmed_fraud_count: int
    legitimate_count: int
    inconclusive_count: int
    immutability_guarantee: str
    cases: List[OfflineEvaluationItem]
