from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_db
from app.models.audit_event import AuditEvent
from app.models.user import User
from app.schemas.audit import AuditEventResponse, PaginatedAuditEventsResponse
from app.core.auth import require_roles

router = APIRouter()


@router.get("/events", response_model=PaginatedAuditEventsResponse)
def list_audit_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    event_type: Optional[str] = Query(None),
    actor_type: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
):
    """
    Retrieves immutable audit event trail.
    Restricted to Administrator and Compliance / Supervisor roles.
    """
    query = db.query(AuditEvent)

    if event_type:
        query = query.filter(AuditEvent.event_type == event_type.upper())
    if actor_type:
        query = query.filter(AuditEvent.actor_type == actor_type.upper())
    if entity_type:
        query = query.filter(AuditEvent.entity_type == entity_type.upper())
    if entity_id:
        query = query.filter(AuditEvent.entity_id == entity_id)
    if date_from:
        query = query.filter(AuditEvent.timestamp >= date_from)
    if date_to:
        query = query.filter(AuditEvent.timestamp <= date_to)

    total = query.count()
    offset = (page - 1) * page_size
    events = query.order_by(desc(AuditEvent.timestamp)).offset(offset).limit(page_size).all()

    total_pages = max(1, (total + page_size - 1) // page_size)

    return {
        "items": events,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }
