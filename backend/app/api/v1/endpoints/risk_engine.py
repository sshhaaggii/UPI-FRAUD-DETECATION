from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.rule import RuleDefinition
from app.models.audit_event import AuditEvent
from app.models.user import User
from app.schemas.rule import RuleResponse, RuleUpdate
from app.services.rules_evaluator import seed_default_rules_if_empty
from app.core.auth import require_roles
from app.core.errors import APIError

router = APIRouter()


@router.get("/rules", response_model=List[RuleResponse])
def get_all_rules(db: Session = Depends(get_db)):
    """
    Lists all heuristic rules with their active status and score impacts.
    """
    seed_default_rules_if_empty(db)
    rules = db.query(RuleDefinition).all()
    return rules


@router.put("/rules/{rule_code}", response_model=RuleResponse)
def update_rule(
    rule_code: str,
    payload: RuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR"))
):
    """
    Update rule configuration (toggle on/off, adjust score weight or parameters).
    Restricted to Administrator and Supervisor roles.
    Logs an immutable audit event for threshold and policy changes.
    """
    rule = db.query(RuleDefinition).filter(RuleDefinition.rule_code == rule_code).first()
    if not rule:
        raise APIError(
            code="RULE_NOT_FOUND",
            message=f"Rule '{rule_code}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND
        )

    old_active = rule.is_active
    old_impact = rule.score_impact
    old_params = dict(rule.parameters) if rule.parameters else {}

    if payload.is_active is not None:
        rule.is_active = payload.is_active
    if payload.score_impact is not None:
        rule.score_impact = payload.score_impact
    if payload.parameters is not None:
        rule.parameters = payload.parameters

    now = datetime.now(timezone.utc)
    audit = AuditEvent(
        event_type="THRESHOLD_UPDATED",
        actor_type="ADMIN" if current_user.role and current_user.role.name == "ROLE_ADMIN" else "SUPERVISOR",
        actor_id=current_user.id,
        entity_type="RULE_DEFINITION",
        entity_id=rule.rule_code,
        event_data={
            "rule_code": rule_code,
            "old_active": old_active,
            "new_active": rule.is_active,
            "old_impact": old_impact,
            "new_impact": rule.score_impact,
            "old_parameters": old_params,
            "new_parameters": rule.parameters,
            "updated_by": current_user.username
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(rule)
    return rule
