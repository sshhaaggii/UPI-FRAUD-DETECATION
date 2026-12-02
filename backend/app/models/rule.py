from datetime import datetime, timezone
from sqlalchemy import String, Float, Boolean, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class RuleDefinition(Base):
    __tablename__ = "rule_definitions"

    rule_code: Mapped[str] = mapped_column(String(50), primary_key=True)
    rule_name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="BEHAVIORAL")  # VELOCITY, GEOGRAPHY, BLACKLIST, AMOUNT
    score_impact: Mapped[float] = mapped_column(Float, default=20.0)  # Additive weight to risk score
    parameters: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
