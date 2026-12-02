from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_db
from app.models.user import User
from app.models.role import Role
from app.models.audit_event import AuditEvent
from app.schemas.auth import UserResponse
from app.schemas.user_admin import UserCreateRequest, UserUpdateRequest, UserAdminResponse
from app.core.auth import require_roles
from app.core.security import get_password_hash
from app.core.errors import APIError

router = APIRouter()


@router.get("", response_model=List[UserResponse])
def list_system_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
):
    """
    Lists all platform users and active roles.
    Restricted to Administrator and Supervisor roles.
    """
    users = db.query(User).order_by(desc(User.created_at)).all()
    results = []
    for u in users:
        results.append({
            "id": u.id,
            "username": u.username,
            "full_name": u.full_name,
            "role": u.role.name if u.role else "ROLE_ANALYST",
            "is_active": u.is_active,
            "last_login_at": u.last_login_at,
            "created_at": u.created_at
        })
    return results


@router.post("", response_model=UserAdminResponse, status_code=status.HTTP_201_CREATED)
def create_system_user(
    payload: UserCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN"))
):
    """
    Creates a new fraud operations user with a specified role.
    Passwords are automatically salted and hashed; plaintext credentials are never stored.
    Restricted to Administrator role.
    """
    username_clean = payload.username.strip().lower()
    existing = db.query(User).filter(User.username == username_clean).first()
    if existing:
        raise APIError(
            code="USERNAME_EXISTS",
            message=f"Username '{username_clean}' already exists.",
            status_code=status.HTTP_400_BAD_REQUEST
        )

    role_clean = payload.role_name.strip().upper()
    role_obj = db.query(Role).filter(Role.name == role_clean).first()
    if not role_obj:
        role_obj = Role(name=role_clean, description=f"System role {role_clean}")
        db.add(role_obj)
        db.flush()

    now = datetime.now(timezone.utc)
    new_user = User(
        username=username_clean,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name.strip(),
        role_id=role_obj.id,
        is_active=True,
        created_at=now,
        updated_at=now
    )
    db.add(new_user)
    db.flush()

    # Create immutable audit record
    audit = AuditEvent(
        event_type="USER_CREATED",
        actor_type="ADMIN",
        actor_id=current_user.id,
        entity_type="USER",
        entity_id=new_user.id,
        event_data={
            "created_username": new_user.username,
            "full_name": new_user.full_name,
            "assigned_role": role_clean,
            "created_by": current_user.username
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(new_user)

    user_resp = {
        "id": new_user.id,
        "username": new_user.username,
        "full_name": new_user.full_name,
        "role": role_clean,
        "is_active": new_user.is_active,
        "last_login_at": None,
        "created_at": new_user.created_at
    }

    return {
        "user": user_resp,
        "message": f"User '{new_user.username}' created successfully with role '{role_clean}'."
    }


@router.patch("/{user_id}", response_model=UserAdminResponse)
def update_system_user(
    user_id: str,
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN"))
):
    """
    Updates an existing user's full name, role, or active status.
    Records changes in immutable audit log.
    Restricted to Administrator role.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise APIError(
            code="USER_NOT_FOUND",
            message=f"User with ID '{user_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND
        )

    now = datetime.now(timezone.utc)
    changes = {}

    if payload.full_name is not None and payload.full_name.strip():
        changes["full_name"] = {"old": user.full_name, "new": payload.full_name.strip()}
        user.full_name = payload.full_name.strip()

    if payload.is_active is not None:
        changes["is_active"] = {"old": user.is_active, "new": payload.is_active}
        user.is_active = payload.is_active

    if payload.role_name is not None:
        role_clean = payload.role_name.strip().upper()
        role_obj = db.query(Role).filter(Role.name == role_clean).first()
        if not role_obj:
            role_obj = Role(name=role_clean, description=f"System role {role_clean}")
            db.add(role_obj)
            db.flush()
        old_role = user.role.name if user.role else "ROLE_ANALYST"
        changes["role"] = {"old": old_role, "new": role_clean}
        user.role_id = role_obj.id

    user.updated_at = now

    audit = AuditEvent(
        event_type="USER_UPDATED",
        actor_type="ADMIN",
        actor_id=current_user.id,
        entity_type="USER",
        entity_id=user.id,
        event_data={
            "target_username": user.username,
            "changes": changes,
            "updated_by": current_user.username
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(user)

    user_resp = {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.name if user.role else "ROLE_ANALYST",
        "is_active": user.is_active,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at
    }

    return {
        "user": user_resp,
        "message": f"User '{user.username}' updated successfully."
    }
