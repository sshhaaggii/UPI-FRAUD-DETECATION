import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator

VPA_REGEX = re.compile(r"^[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z0-9]{2,32}$")
VALID_CHANNELS = {"P2P", "P2M", "QR_CODE", "COLLECT_REQUEST"}


class TransactionBase(BaseModel):
    sender_vpa: str = Field(..., json_schema_extra={"example": "rahul.sharma@okhdfcbank"})
    receiver_vpa: str = Field(..., json_schema_extra={"example": "swiggy@icici"})
    amount: float = Field(..., gt=0, le=500000, json_schema_extra={"example": 850.0})
    channel: str = Field(default="P2P", json_schema_extra={"example": "P2P"})
    device_id: Optional[str] = Field(default=None, json_schema_extra={"example": "DEV_99A1BC2D"})
    ip_address: Optional[str] = Field(default=None, json_schema_extra={"example": "192.168.1.105"})
    city: Optional[str] = Field(default="Bengaluru", json_schema_extra={"example": "Bengaluru"})
    scenario_type: Optional[str] = Field(default="NORMAL", json_schema_extra={"example": "NORMAL"})

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Transaction amount must be strictly greater than 0.")
        if v > 500000.0:
            raise ValueError("Transaction amount exceeds maximum permissible UPI limit of ₹500,000.")
        return round(v, 2)

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        v_upper = v.upper().strip()
        if v_upper not in VALID_CHANNELS:
            raise ValueError(f"Invalid channel '{v}'. Allowed channels: {list(VALID_CHANNELS)}")
        return v_upper

    @field_validator("sender_vpa", "receiver_vpa")
    @classmethod
    def validate_vpa_format(cls, v: str) -> str:
        if not v or not VPA_REGEX.match(v.strip()):
            raise ValueError(f"Invalid UPI VPA format '{v}'. Expected format: handle@bank (e.g. user@okhdfcbank)")
        return v.strip().lower()


class TransactionScoreRequest(TransactionBase):
    model_config = ConfigDict(extra="forbid")  # Strictly rejects credentials (pin, otp, cvv, password)

    device_changed: Optional[bool] = Field(default=False)
    location_changed: Optional[bool] = Field(default=False)
    is_new_recipient: Optional[bool] = Field(default=False)
    receiver_risk_flag: Optional[bool] = Field(default=False)
    sender_avg_amount_30d: Optional[float] = Field(default=1500.0, ge=10.0, le=100000.0)
    simulated_velocity_10m: Optional[int] = Field(default=0, ge=0, le=100)
    simulated_velocity_1h: Optional[int] = Field(default=0, ge=0, le=500)


# Backward compatibility alias
TransactionSimulateRequest = TransactionScoreRequest


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    txn_reference: str
    payer_token: str
    payee_token: str
    masked_payer_vpa: str
    masked_payee_vpa: str
    sender_vpa: Optional[str] = None
    receiver_vpa: Optional[str] = None
    amount: float
    currency: str = "INR"
    channel: str
    location_city: str
    city: Optional[str] = None
    timestamp: datetime
    status: str
    scenario_type: str
    risk_score: Optional[float] = None
    risk_tier: Optional[str] = None


class PaginatedTransactionsResponse(BaseModel):
    items: List[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ReasonCodeDetail(BaseModel):
    code: str
    category: str
    description: str
    severity: str


class ScoreResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    transaction_id: Optional[str] = None
    risk_score: float
    risk_tier: str
    ml_probability: float
    rule_score: float
    recommendation: str
    triggered_rules: List[Dict[str, Any]] = []
    triggered_reason_codes: List[ReasonCodeDetail] = []
    top_factors: List[Dict[str, Any]] = []
    evaluation_latency_ms: Optional[float] = None
    assessed_at: datetime


class TransactionScoreResponse(BaseModel):
    transaction: TransactionResponse
    risk_score: ScoreResult


class TransactionDetailResponse(BaseModel):
    transaction: TransactionResponse
    features: Optional[Dict[str, Any]] = None
    risk_score: Optional[ScoreResult] = None
    reviews: List[Dict[str, Any]] = []
    audit_events: List[Dict[str, Any]] = []
