import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_type: Mapped[str] = mapped_column(String(60), index=True, nullable=False)  # TRANSACTION_INGESTED, TRANSACTION_SCORED, ANALYST_REVIEW_DECISION, RULE_UPDATED, MODEL_REGISTERED
    actor_type: Mapped[str] = mapped_column(String(30), default="SYSTEM")  # SYSTEM, ANALYST, ADMIN, API_CLIENT
    actor_id: Mapped[str] = mapped_column(String(64), nullable=True)
    entity_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)  # TRANSACTION, RISK_SCORE, ANALYST_REVIEW, RULE_DEFINITION, MODEL_VERSION, USER
    entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    event_data: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
