import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class TransactionFeature(Base):
    __tablename__ = "transaction_features"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id: Mapped[str] = mapped_column(String(36), ForeignKey("transactions.id"), unique=True, index=True, nullable=False)
    hour_of_day: Mapped[int] = mapped_column(Integer, nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    is_weekend: Mapped[bool] = mapped_column(Boolean, default=False)
    device_changed: Mapped[bool] = mapped_column(Boolean, default=False)
    location_changed: Mapped[bool] = mapped_column(Boolean, default=False)
    sender_avg_amount_30d: Mapped[float] = mapped_column(Float, default=1500.0)
    amount_to_avg_ratio: Mapped[float] = mapped_column(Float, default=1.0)
    txn_velocity_10m: Mapped[int] = mapped_column(Integer, default=0)
    txn_velocity_1h: Mapped[int] = mapped_column(Integer, default=0)
    is_new_recipient: Mapped[bool] = mapped_column(Boolean, default=False)
    receiver_risk_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    geo_distance_km: Mapped[float] = mapped_column(Float, nullable=True)
    raw_features_json: Mapped[dict] = mapped_column(JSON, default=dict)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    transaction = relationship("Transaction", back_populates="features")
