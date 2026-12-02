from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    risk_assessment_id: str
    severity: str
    status: str
    analyst_notes: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None
    
    # Nested information for frontend convenience
    transaction_details: Optional[Dict[str, Any]] = None
    risk_score: Optional[float] = None
    risk_tier: Optional[str] = None


class AlertStatusUpdate(BaseModel):
    status: str  # OPEN, INVESTIGATING, CONFIRMED_FRAUD, FALSE_POSITIVE
    analyst_notes: Optional[str] = None
