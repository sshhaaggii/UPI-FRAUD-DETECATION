from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.role import Role
from app.schemas.auth import LoginRequest, DevLoginRequest, TokenResponse, UserResponse
from app.core.config import settings
from app.core.security import verify_password, create_access_token
from app.core.auth import get_current_user
from app.core.errors import APIError

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """
    Standard user authentication. Verifies password against PBKDF2 hash.
    Never stores or logs plaintext passwords.
    """
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise APIError(
            code="INVALID_CREDENTIALS",
            message="Invalid username or password.",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

    if not user.is_active:
        raise APIError(
            code="ACCOUNT_INACTIVE",
            message="User account is deactivated.",
            status_code=status.HTTP_403_FORBIDDEN
        )

    # Record last login
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    role_name = user.role.name if user.role else "ROLE_ANALYST"
    token = create_access_token(data={"sub": user.id, "username": user.username, "role": role_name})

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in_minutes": 60 * 24,
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": role_name,
            "is_active": user.is_active,
            "last_login_at": user.last_login_at,
            "created_at": user.created_at
        }
    }


@router.post("/dev-login", response_model=TokenResponse)
def dev_login(payload: DevLoginRequest, db: Session = Depends(get_db)):
    """
    Convenience development login for rapid demonstration and testing.
    Authenticates by username without requiring password entry.
    Strictly disabled when ENVIRONMENT is configured as 'production'.
    """
    if settings.ENVIRONMENT.lower() == "production":
        raise APIError(
            code="FEATURE_DISABLED",
            message="Development login is disabled in production environments.",
            status_code=status.HTTP_403_FORBIDDEN
        )

    username = payload.username.strip()
    user = db.query(User).filter(User.username == username).first()
    if not user:
        # Fallback to the first available analyst or admin
        user = db.query(User).first()
        if not user:
            raise APIError(
                code="NO_USERS_FOUND",
                message="No users found in database. Please run database seed.",
                status_code=status.HTTP_404_NOT_FOUND
            )

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    role_name = user.role.name if user.role else "ROLE_ANALYST"
    token = create_access_token(data={"sub": user.id, "username": user.username, "role": role_name})

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in_minutes": 60 * 24,
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": role_name,
            "is_active": user.is_active,
            "last_login_at": user.last_login_at,
            "created_at": user.created_at
        }
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(user: User = Depends(get_current_user)):
    """
    Returns authenticated user profile.
    Sensitive credentials and password hashes are strictly omitted.
    """
    role_name = user.role.name if user.role else "ROLE_ANALYST"
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": role_name,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at
    }
