import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_tag: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    algorithm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    training_dataset_size: Mapped[int] = mapped_column(Integer, default=30000)
    fraud_ratio: Mapped[float] = mapped_column(Float, default=0.045)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    hyperparameters: Mapped[dict] = mapped_column(JSON, default=dict)
    feature_list: Mapped[list] = mapped_column(JSON, default=list)
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    retired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    risk_scores = relationship("RiskScore", back_populates="model_version")
