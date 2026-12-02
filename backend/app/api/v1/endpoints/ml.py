from fastapi import APIRouter, BackgroundTasks, Depends
from app.services.ml_service import ml_service
from ml.train import train_and_evaluate_model
from app.core.auth import require_roles
from app.models.user import User

router = APIRouter()


@router.get("/metrics")
def get_model_metrics():
    """
    Returns metrics and explainability features for the ML model.
    """
    info = ml_service.get_model_info()
    return info


@router.post("/retrain")
def retrain_model_pipeline(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
):
    """
    Triggers re-generation of synthetic training data and model refitting in background.
    Restricted to Administrator and Supervisor roles.
    """
    background_tasks.add_task(train_and_evaluate_model)
    return {"message": "Model retraining initiated in background task."}
