from datetime import datetime, timezone
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, BackgroundTasks, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.model_version import ModelVersion
from app.models.audit_event import AuditEvent
from app.models.user import User
from app.schemas.model import (
    ModelVersionResponse,
    ModelComparisonResponse,
    FeatureManifestResponse,
    RetrainResponse,
    ModelMonitoringSummaryResponse
)
from app.core.auth import require_roles
from app.services.ml_service import ml_service
from ml.train import train_and_evaluate_model
from app.core.errors import APIError

router = APIRouter()


@router.get("/active", response_model=ModelVersionResponse)
def get_active_model_version(db: Session = Depends(get_db)):
    """
    Returns the currently active production machine learning model version,
    algorithm metadata, hyperparameters, and validation benchmark metrics.
    """
    active_m = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    if not active_m:
        info = ml_service.get_model_info()
        return {
            "version_tag": "v1.0.0-hgbc",
            "algorithm_name": "HistGradientBoostingClassifier + ColumnTransformer",
            "description": "Production candidate scikit-learn model",
            "training_dataset_size": info.get("metrics", {}).get("total_trained_records", 30000),
            "fraud_ratio": 0.045,
            "metrics": info.get("metrics", {}),
            "hyperparameters": {
                "max_iter": 150,
                "learning_rate": 0.08,
                "max_depth": 6,
                "class_weight": "balanced"
            },
            "feature_list": info.get("features", []),
            "is_active": True,
            "created_at": "2026-11-24T18:00:00Z"
        }

    return active_m


@router.get("/monitoring-summary", response_model=ModelMonitoringSummaryResponse)
def get_model_monitoring_summary(db: Session = Depends(get_db)):
    """
    Returns full operational model monitoring telemetry:
    - Active model and feature manifest version
    - Time-based training & evaluation windows
    - Offline validation metrics (Precision, Recall, PR-AUC, Confusion Matrix)
    - Live label status & explanation of why supervised metrics are unavailable on real-time stream
    - Score distribution across tiers
    - Recent transaction volume and flagged rate
    - Data quality integrity telemetry
    - Simple feature drift indicators comparing real-time inferences against training baseline
    """
    return ml_service.get_monitoring_summary(db)


@router.get("/versions", response_model=List[ModelVersionResponse])
def list_registered_model_versions(db: Session = Depends(get_db)):
    """
    Lists all registered model versions in the database (e.g. v1.0.0-logistic, v1.0.0-hgbc).
    """
    return db.query(ModelVersion).order_by(ModelVersion.created_at.desc()).all()


@router.get("/comparison", response_model=ModelComparisonResponse)
def get_model_benchmarks_comparison():
    """
    Returns comparative evaluation metrics comparing:
    1. Heuristic Rules Baseline
    2. Logistic Regression (linear interpretable log-odds model)
    3. Tree-based Classifier (HistGradientBoostingClassifier)
    Evaluated on a held-out stratified test set using pre-authorization features.
    """
    return ml_service.get_model_comparison()


@router.get("/features", response_model=FeatureManifestResponse)
def get_versioned_feature_manifest():
    """
    Returns the formalized, versioned feature manifest documenting all signals
    available strictly at transaction authorization time.
    """
    return ml_service.get_feature_manifest()


@router.get("/coefficients")
def get_logistic_regression_coefficients():
    """
    Returns linear feature weights, odds ratios, and scaler parameters for
    interpretable Logistic Regression explainability.
    """
    return ml_service.get_logistic_coefficients()


@router.post("/retrain", response_model=RetrainResponse)
def trigger_model_retrain(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
):
    """
    Schedules asynchronous retraining and comparative benchmarking of:
    - Rules Baseline
    - Logistic Regression
    - HistGradientBoostingClassifier
    Restricted to Administrator and Supervisor roles.
    Emits an immutable audit event for model retraining initiation.
    """
    now = datetime.now(timezone.utc)
    audit = AuditEvent(
        event_type="MODEL_RETRAIN_TRIGGERED",
        actor_type="ADMIN" if "ADMIN" in (current_user.role.name if current_user.role else "") else "SUPERVISOR",
        actor_id=current_user.id,
        entity_type="MODEL_PIPELINE",
        entity_id="retrain_job",
        event_data={
            "triggered_by": current_user.username,
            "target_version": "v1.1.0-hgbc"
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()

    background_tasks.add_task(train_and_evaluate_model)
    return {
        "message": "Comparative model retraining pipeline initiated successfully in background task.",
        "task_status": "SCHEDULED",
        "target_version": "v1.1.0-hgbc"
    }


@router.post("/{version_tag}/activate", response_model=ModelVersionResponse)
def activate_model_version(
    version_tag: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN"))
):
    """
    Promotes a registered model version to active production status.
    Deactivates any currently active version and emits an immutable audit event.
    Restricted to Administrator role.
    """
    target = db.query(ModelVersion).filter(ModelVersion.version_tag == version_tag).first()
    if not target:
        raise APIError(
            code="MODEL_VERSION_NOT_FOUND",
            message=f"Model version '{version_tag}' was not found in registry.",
            status_code=status.HTTP_404_NOT_FOUND
        )

    # Deactivate all others
    all_versions = db.query(ModelVersion).all()
    for m in all_versions:
        m.is_active = (m.version_tag == version_tag)

    now = datetime.now(timezone.utc)
    audit = AuditEvent(
        event_type="MODEL_ACTIVATED",
        actor_type="ADMIN",
        actor_id=current_user.id,
        entity_type="MODEL_VERSION",
        entity_id=version_tag,
        event_data={
            "version_tag": version_tag,
            "algorithm": target.algorithm_name,
            "activated_by": current_user.username
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(target)
    return target

