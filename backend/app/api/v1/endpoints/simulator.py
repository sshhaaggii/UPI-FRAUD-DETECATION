from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.seed import seed_database
from app.core.config import settings
from app.core.auth import require_roles
from app.models.user import User
from app.core.errors import APIError

router = APIRouter()


@router.post("/seed-demo-data")
def seed_demo_transactions(
    force: bool = Query(True, description="Force re-seeding even if records exist"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN"))
):
    """
    Seeds database with realistic synthetic transactions, separate features,
    risk scores, analyst reviews, model versions, and audit events.
    Strictly disabled in production mode.
    Restricted to Administrator role.
    """
    if settings.ENVIRONMENT.lower() == "production":
        raise APIError(
            code="FEATURE_DISABLED",
            message="Demo data seeding endpoint is disabled in production environments.",
            status_code=status.HTTP_403_FORBIDDEN
        )
    result = seed_database(db, force=force)
    return result
