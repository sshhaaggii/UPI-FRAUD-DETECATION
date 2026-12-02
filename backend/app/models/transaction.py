import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0 AND amount <= 500000", name="check_valid_amount_range"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    txn_reference: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    payer_token: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    payee_token: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    masked_payer_vpa: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    masked_payee_vpa: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    channel: Mapped[str] = mapped_column(String(30), default="P2P")  # P2P, P2M, QR_CODE, COLLECT_REQUEST
    device_fingerprint_token: Mapped[str] = mapped_column(String(64), nullable=True)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    location_city: Mapped[str] = mapped_column(String(64), default="Bengaluru")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    status: Mapped[str] = mapped_column(String(30), default="APPROVED")  # APPROVED, CHALLENGED_OTP, BLOCKED, SETTLED
    scenario_type: Mapped[str] = mapped_column(String(50), default="NORMAL")

    # Relationships to separate entities
    features = relationship("TransactionFeature", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    risk_score = relationship("RiskScore", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    reviews = relationship("AnalystReview", back_populates="transaction", cascade="all, delete-orphan")

    # Compatibility properties for existing API endpoints
    @property
    def sender_vpa(self) -> str:
        return self.masked_payer_vpa

    @sender_vpa.setter
    def sender_vpa(self, value: str):
        self.masked_payer_vpa = value

    @property
    def receiver_vpa(self) -> str:
        return self.masked_payee_vpa

    @receiver_vpa.setter
    def receiver_vpa(self, value: str):
        self.masked_payee_vpa = value

    @property
    def city(self) -> str:
        return self.location_city

    @city.setter
    def city(self, value: str):
        self.location_city = value

    @property
    def device_id(self) -> str:
        return self.device_fingerprint_token

    @device_id.setter
    def device_id(self, value: str):
        self.device_fingerprint_token = value

    @property
    def ip_address(self) -> str:
        return self.ip_hash

    @ip_address.setter
    def ip_address(self, value: str):
        self.ip_hash = value

    @property
    def risk_assessment(self):
        return self.risk_score
