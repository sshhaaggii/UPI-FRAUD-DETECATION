from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict


class RuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rule_code: str
    rule_name: str
    description: str
    category: str
    score_impact: float
    parameters: Dict[str, Any]
    is_active: bool
    updated_at: datetime


class RuleUpdate(BaseModel):
    is_active: Optional[bool] = None
    score_impact: Optional[float] = None
    parameters: Optional[Dict[str, Any]] = None
