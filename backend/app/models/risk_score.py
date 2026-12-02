import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id: Mapped[str] = mapped_column(String(36), ForeignKey("transactions.id"), unique=True, index=True, nullable=False)
    model_version_id: Mapped[str] = mapped_column(String(36), ForeignKey("model_versions.id"), nullable=True, index=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 to 100.0
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    ml_probability: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 to 1.0
    rule_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0.0 to 100.0
    recommendation: Mapped[str] = mapped_column(String(30), nullable=False)  # ALLOW, CHALLENGE_OTP, BLOCK
    triggered_rules: Mapped[list] = mapped_column(JSON, default=list)
    top_factors: Mapped[list] = mapped_column(JSON, default=list)
    evaluation_latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    transaction = relationship("Transaction", back_populates="risk_score")
    model_version = relationship("ModelVersion", back_populates="risk_scores")
    reviews = relationship("AnalystReview", back_populates="risk_score", cascade="all, delete-orphan")

    @property
    def alert(self):
        return self.reviews[0] if self.reviews else None


# Backward compatibility alias
RiskAssessment = RiskScore
