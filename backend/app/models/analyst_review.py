import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class AnalystReview(Base):
    __tablename__ = "analyst_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id: Mapped[str] = mapped_column(String(36), ForeignKey("transactions.id"), index=True, nullable=False)
    risk_score_id: Mapped[str] = mapped_column(String(36), ForeignKey("risk_scores.id"), nullable=True, index=True)
    analyst_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH")  # LOW, MEDIUM, HIGH, CRITICAL
    review_status: Mapped[str] = mapped_column(String(30), default="OPEN", index=True)  # OPEN, INVESTIGATING, RESOLVED, CLOSED
    decision: Mapped[str] = mapped_column(String(30), nullable=True)  # CONFIRMED_FRAUD, FALSE_POSITIVE, SUSPICIOUS_MONITOR, WHITELISTED
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    analyst_notes: Mapped[str] = mapped_column(Text, nullable=True)
    action_taken: Mapped[str] = mapped_column(String(50), nullable=True)  # BLOCK_PAYEE_TOKEN, CHALLENGE_SUBSEQUENT, REPORT_NPCI_SIM, NONE
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    transaction = relationship("Transaction", back_populates="reviews")
    risk_score = relationship("RiskScore", back_populates="reviews")
    analyst = relationship("User", back_populates="analyst_reviews")

    # Compatibility properties for existing Alert endpoints
    @property
    def status(self) -> str:
        return self.review_status

    @status.setter
    def status(self, val: str):
        self.review_status = val

    @property
    def risk_assessment_id(self) -> str:
        return self.risk_score_id

    @risk_assessment_id.setter
    def risk_assessment_id(self, val: str):
        self.risk_score_id = val

    @property
    def resolved_at(self):
        return self.reviewed_at

    @resolved_at.setter
    def resolved_at(self, val):
        self.reviewed_at = val

    @property
    def risk_assessment(self):
        return self.risk_score


# Backward compatibility alias
FraudAlert = AnalystReview
