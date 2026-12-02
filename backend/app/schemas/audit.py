from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict


class AuditEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    actor_type: str
    actor_id: Optional[str] = None
    entity_type: str
    entity_id: Optional[str] = None
    ip_hash: Optional[str] = None
    event_data: Dict[str, Any]
    timestamp: datetime


class PaginatedAuditEventsResponse(BaseModel):
    items: List[AuditEventResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
