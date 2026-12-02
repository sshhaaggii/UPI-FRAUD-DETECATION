from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, or_

from app.db.session import get_db
from app.models.analyst_review import AnalystReview
from app.models.transaction import Transaction
from app.models.transaction_feature import TransactionFeature
from app.models.risk_score import RiskScore
from app.models.audit_event import AuditEvent
from app.models.user import User
from app.schemas.review import (
    ReviewDetailResponse,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    ReviewClaimResponse,
    ReviewAssignRequest,
    ReviewAssignResponse,
    ReviewNoteRequest,
    ReviewHistoryItem,
    ReviewHistoryResponse,
    OfflineEvaluationItem,
    OfflineEvaluationResponse
)
from app.core.auth import require_roles, get_current_user
from app.core.errors import APIError

router = APIRouter()


def _get_or_create_review(review_id: str, db: Session) -> AnalystReview:
    """Helper to retrieve an AnalystReview case by either review.id or transaction_id."""
    r = db.query(AnalystReview).filter(
        or_(AnalystReview.id == review_id, AnalystReview.transaction_id == review_id)
    ).first()
    if not r:
        txn_match = db.query(Transaction).filter(Transaction.id == review_id).first()
        if txn_match:
            score_match = db.query(RiskScore).filter(RiskScore.transaction_id == txn_match.id).first()
            now = datetime.now(timezone.utc)
            r = AnalystReview(
                transaction_id=txn_match.id,
                risk_score_id=score_match.id if score_match else None,
                severity=score_match.risk_tier if score_match else "MEDIUM",
                review_status="OPEN",
                priority="HIGH" if score_match and score_match.risk_tier in ["HIGH", "CRITICAL"] else "MEDIUM",
                created_at=now
            )
            db.add(r)
            db.flush()
        else:
            raise APIError(
                code="REVIEW_NOT_FOUND",
                message=f"Review case or transaction '{review_id}' was not found.",
                status_code=status.HTTP_404_NOT_FOUND
            )
    return r


def _build_review_history(review: AnalystReview, db: Session) -> List[ReviewHistoryItem]:
    """Build chronological history of audit events and actions for this review case."""
    audit_records = db.query(AuditEvent).filter(
        or_(
            (AuditEvent.entity_type == "ANALYST_REVIEW") & (AuditEvent.entity_id == review.id),
            (AuditEvent.entity_type == "TRANSACTION") & (AuditEvent.entity_id == review.transaction_id)
        )
    ).order_by(asc(AuditEvent.timestamp)).all()

    items: List[ReviewHistoryItem] = []

    # Initial case generation event
    items.append(ReviewHistoryItem(
        timestamp=review.created_at,
        event_type="CASE_FLAGGED",
        actor_id=None,
        actor_username="SYSTEM",
        summary=f"Case flagged for manual investigation with {review.severity} severity.",
        details={"severity": review.severity, "priority": review.priority}
    ))

    for a in audit_records:
        username = a.event_data.get("analyst_username") or a.event_data.get("assigned_to") or a.actor_type
        summary = ""
        if a.event_type == "ANALYST_REVIEW_CLAIMED":
            summary = f"Case claimed by {username} for active investigation."
        elif a.event_type == "ANALYST_REVIEW_ASSIGNED":
            by_user = a.event_data.get("assigned_by", "Supervisor")
            to_user = a.event_data.get("assigned_to", "Analyst")
            summary = f"Case assigned to {to_user} by {by_user}."
        elif a.event_type == "ANALYST_REVIEW_NOTE_ADDED":
            summary = f"Investigation note added by {username}."
        elif a.event_type == "ANALYST_REVIEW_DECISION":
            dec = a.event_data.get("decision", "RESOLVED")
            summary = f"Case determination recorded as {dec} by {username}."
        else:
            summary = f"Audit action {a.event_type} recorded."

        items.append(ReviewHistoryItem(
            timestamp=a.timestamp,
            event_type=a.event_type,
            actor_id=a.actor_id,
            actor_username=username,
            summary=summary,
            details=a.event_data
        ))

    return items


def _enrich_review_response(r: AnalystReview, db: Session, include_history: bool = False) -> Dict[str, Any]:
    """Enriches an AnalystReview entity into the standard ReviewDetailResponse dictionary."""
    txn = db.query(Transaction).filter(Transaction.id == r.transaction_id).first()
    score = db.query(RiskScore).filter(RiskScore.id == r.risk_score_id).first() if r.risk_score_id else None
    analyst = db.query(User).filter(User.id == r.analyst_id).first() if r.analyst_id else None

    history = _build_review_history(r, db) if include_history else None

    return {
        "id": r.id,
        "transaction_id": r.transaction_id,
        "risk_score_id": r.risk_score_id,
        "analyst_id": r.analyst_id,
        "analyst_name": analyst.full_name if analyst else (analyst.username if analyst else None),
        "severity": r.severity,
        "review_status": r.review_status,
        "decision": r.decision,
        "priority": r.priority,
        "analyst_notes": r.analyst_notes,
        "action_taken": r.action_taken,
        "reviewed_at": r.reviewed_at,
        "created_at": r.created_at,
        "updated_at": r.updated_at,
        "transaction_summary": {
            "txn_reference": txn.txn_reference if txn else "",
            "amount": txn.amount if txn else 0.0,
            "masked_payer_vpa": txn.masked_payer_vpa if txn else "",
            "masked_payee_vpa": txn.masked_payee_vpa if txn else "",
            "city": txn.location_city if txn else "",
            "channel": txn.channel if txn else ""
        } if txn else None,
        "risk_score_summary": {
            "risk_score": score.risk_score if score else None,
            "risk_tier": score.risk_tier if score else None,
            "recommendation": score.recommendation if score else None
        } if score else None,
        "history": [h.model_dump() for h in history] if history else None
    }


@router.get("/queue", response_model=List[ReviewDetailResponse])
def get_review_queue(
    review_status: Optional[str] = Query(None, description="OPEN, INVESTIGATING, RESOLVED, CLOSED"),
    priority: Optional[str] = Query(None, description="CRITICAL, HIGH, MEDIUM, LOW"),
    severity: Optional[str] = Query(None, description="CRITICAL, HIGH, MEDIUM, LOW"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Returns the triage queue of transactions requiring human fraud analyst review.
    Authorized for Analyst, Supervisor, and Admin roles.
    """
    query = db.query(AnalystReview)
    if review_status:
        query = query.filter(AnalystReview.review_status == review_status.upper())
    if priority:
        query = query.filter(AnalystReview.priority == priority.upper())
    if severity:
        query = query.filter(AnalystReview.severity == severity.upper())

    reviews = query.order_by(desc(AnalystReview.created_at)).limit(limit).all()
    return [_enrich_review_response(r, db, include_history=False) for r in reviews]


@router.get("/offline-evaluation", response_model=OfflineEvaluationResponse)
def export_offline_evaluation_dataset(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ADMIN", "ROLE_SUPERVISOR", "ROLE_ANALYST"))
):
    """
    Exports resolved analyst review outcomes paired with authorization-time features
    for prospective offline model evaluation, retraining, and calibration benchmarks.

    CRITICAL ARCHITECTURAL GUARANTEE:
    Review decisions are never used retroactively to alter the original transaction's
    authorization risk score. Pre-authorization risk scores remain completely immutable.
    """
    resolved_reviews = db.query(AnalystReview).filter(
        AnalystReview.decision.isnot(None)
    ).order_by(desc(AnalystReview.reviewed_at)).all()

    cases: List[OfflineEvaluationItem] = []
    fraud_count = 0
    legit_count = 0
    inconclusive_count = 0

    for r in resolved_reviews:
        score = db.query(RiskScore).filter(RiskScore.id == r.risk_score_id).first() if r.risk_score_id else None
        features_rec = db.query(TransactionFeature).filter(TransactionFeature.transaction_id == r.transaction_id).first()
        analyst = db.query(User).filter(User.id == r.analyst_id).first() if r.analyst_id else None

        dec_upper = (r.decision or "").upper()
        ground_truth: Optional[int] = None
        if dec_upper == "CONFIRMED_FRAUD":
            ground_truth = 1
            fraud_count += 1
        elif dec_upper in ["LEGITIMATE", "FALSE_POSITIVE", "WHITELISTED"]:
            ground_truth = 0
            legit_count += 1
        elif dec_upper in ["INCONCLUSIVE", "SUSPICIOUS_MONITOR"]:
            ground_truth = None
            inconclusive_count += 1

        feature_dict: Dict[str, Any] = {}
        if features_rec:
            feature_dict = {
                "amount": features_rec.amount if hasattr(features_rec, "amount") else (score.transaction.amount if score and score.transaction else 0.0),
                "sender_avg_amount_30d": features_rec.sender_avg_amount_30d,
                "amount_to_avg_ratio": features_rec.amount_to_avg_ratio,
                "txn_velocity_10m": features_rec.txn_velocity_10m,
                "txn_velocity_1h": features_rec.txn_velocity_1h,
                "device_changed": features_rec.device_changed,
                "location_changed": features_rec.location_changed,
                "is_new_recipient": features_rec.is_new_recipient,
                "receiver_risk_flag": features_rec.receiver_risk_flag,
                "hour_of_day": features_rec.hour_of_day,
                "day_of_week": features_rec.day_of_week,
                "is_weekend": features_rec.is_weekend,
            }

        cases.append(OfflineEvaluationItem(
            review_id=r.id,
            transaction_id=r.transaction_id,
            decision=dec_upper,
            ground_truth_label=ground_truth,
            pre_auth_features=feature_dict,
            original_risk_score=score.risk_score if score else 0.0,
            original_risk_tier=score.risk_tier if score else r.severity,
            reviewed_at=r.reviewed_at,
            analyst_name=analyst.full_name if analyst else None
        ))

    return OfflineEvaluationResponse(
        total_cases=len(cases),
        confirmed_fraud_count=fraud_count,
        legitimate_count=legit_count,
        inconclusive_count=inconclusive_count,
        immutability_guarantee=(
            "Original transaction risk scores and features are immutable. Review decisions "
            "are preserved solely as external ground truth labels for prospective offline "
            "model benchmarking and recalibration."
        ),
        cases=cases
    )


@router.get("/{review_id}", response_model=ReviewDetailResponse)
def get_review_detail(
    review_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Fetch a specific analyst review case by review ID or transaction ID.
    Includes full chronological history of audit events.
    """
    r = _get_or_create_review(review_id, db)
    return _enrich_review_response(r, db, include_history=True)


@router.get("/{review_id}/history", response_model=ReviewHistoryResponse)
def get_review_case_history(
    review_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Fetches the chronological event history for a review case, including
    claim actions, assignments, note entries, and final determination.
    """
    r = _get_or_create_review(review_id, db)
    history_items = _build_review_history(r, db)
    return {
        "review_id": r.id,
        "transaction_id": r.transaction_id,
        "history": history_items
    }


@router.post("/{review_id}/claim", response_model=ReviewClaimResponse)
def claim_review_case(
    review_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Assigns the review case directly to the authenticated analyst for investigation.
    Sets status to 'INVESTIGATING' and records an immutable audit event.
    """
    r = _get_or_create_review(review_id, db)
    now = datetime.now(timezone.utc)

    r.analyst_id = current_user.id
    r.review_status = "INVESTIGATING"
    r.updated_at = now

    audit = AuditEvent(
        event_type="ANALYST_REVIEW_CLAIMED",
        actor_type="ANALYST",
        actor_id=current_user.id,
        entity_type="ANALYST_REVIEW",
        entity_id=r.id,
        event_data={
            "transaction_id": r.transaction_id,
            "analyst_id": current_user.id,
            "analyst_username": current_user.username,
            "analyst_full_name": current_user.full_name
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(r)

    enriched = _enrich_review_response(r, db, include_history=True)
    return {
        "review": enriched,
        "message": f"Case '{r.id}' claimed successfully by {current_user.full_name}."
    }


@router.post("/{review_id}/assign", response_model=ReviewAssignResponse)
def assign_review_case(
    review_id: str,
    payload: ReviewAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Assigns or delegates a review case to a designated analyst.
    Permitted for Supervisors, Administrators, or reviewing Analysts.
    """
    r = _get_or_create_review(review_id, db)

    # Find target user
    target_user: Optional[User] = None
    if payload.analyst_id:
        target_user = db.query(User).filter(User.id == payload.analyst_id).first()
    elif payload.analyst_username:
        target_user = db.query(User).filter(User.username == payload.analyst_username.strip()).first()
    else:
        raise APIError(
            code="MISSING_TARGET_ANALYST",
            message="Either analyst_id or analyst_username must be provided.",
            status_code=status.HTTP_400_BAD_REQUEST
        )

    if not target_user:
        raise APIError(
            code="ANALYST_NOT_FOUND",
            message=f"Target analyst user '{payload.analyst_id or payload.analyst_username}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND
        )

    now = datetime.now(timezone.utc)
    r.analyst_id = target_user.id
    r.review_status = "INVESTIGATING"
    r.updated_at = now

    audit = AuditEvent(
        event_type="ANALYST_REVIEW_ASSIGNED",
        actor_type="SUPERVISOR" if current_user.role and current_user.role.name in ["ROLE_SUPERVISOR", "ROLE_ADMIN"] else "ANALYST",
        actor_id=current_user.id,
        entity_type="ANALYST_REVIEW",
        entity_id=r.id,
        event_data={
            "transaction_id": r.transaction_id,
            "assigned_to": target_user.username,
            "assigned_to_name": target_user.full_name,
            "assigned_by": current_user.username,
            "notes": payload.notes
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(r)

    enriched = _enrich_review_response(r, db, include_history=True)
    return {
        "review": enriched,
        "message": f"Case '{r.id}' successfully assigned to {target_user.full_name}."
    }


@router.post("/{review_id}/notes", response_model=ReviewDetailResponse)
def add_review_note(
    review_id: str,
    payload: ReviewNoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Appends an investigation note to the review case and records an immutable audit event.
    """
    r = _get_or_create_review(review_id, db)
    now = datetime.now(timezone.utc)

    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    new_note_entry = f"[{timestamp_str}] {current_user.username}: {payload.notes.strip()}"
    if r.analyst_notes:
        r.analyst_notes = f"{r.analyst_notes}\n\n{new_note_entry}"
    else:
        r.analyst_notes = new_note_entry

    r.updated_at = now

    audit = AuditEvent(
        event_type="ANALYST_REVIEW_NOTE_ADDED",
        actor_type="ANALYST",
        actor_id=current_user.id,
        entity_type="ANALYST_REVIEW",
        entity_id=r.id,
        event_data={
            "transaction_id": r.transaction_id,
            "analyst_username": current_user.username,
            "note_snippet": payload.notes[:100]
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(r)

    return _enrich_review_response(r, db, include_history=True)


@router.post("/{review_id}/decision", response_model=ReviewDecisionResponse)
def submit_review_decision(
    review_id: str,
    payload: ReviewDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ROLE_ANALYST", "ROLE_SUPERVISOR", "ROLE_ADMIN"))
):
    """
    Submits or updates an analyst triage decision for a flagged transaction.

    Allowed determinations:
    - CONFIRMED_FRAUD: Unauthorized account takeover or malicious transfer
    - LEGITIMATE (or FALSE_POSITIVE, WHITELISTED): Genuine authorized payment
    - INCONCLUSIVE (or SUSPICIOUS_MONITOR): Indeterminate, requires extended monitoring

    CRITICAL ARCHITECTURAL GUARANTEE:
    This determination resolves the review case and is preserved for offline model evaluation,
    but NEVER retroactively rescores the original transaction or alters authorization-time features.
    """
    r = _get_or_create_review(review_id, db)
    now = datetime.now(timezone.utc)

    decision_input = payload.decision.strip().upper()
    valid_decisions = [
        "CONFIRMED_FRAUD",
        "LEGITIMATE",
        "INCONCLUSIVE",
        "FALSE_POSITIVE",
        "WHITELISTED",
        "SUSPICIOUS_MONITOR"
    ]
    if decision_input not in valid_decisions:
        raise APIError(
            code="INVALID_DECISION",
            message=f"Invalid decision '{decision_input}'. Allowed: {valid_decisions}",
            status_code=status.HTTP_400_BAD_REQUEST
        )

    # Standardize to core canonical categories
    canonical_decision = decision_input
    if decision_input in ["FALSE_POSITIVE", "WHITELISTED"]:
        canonical_decision = "LEGITIMATE"
    elif decision_input == "SUSPICIOUS_MONITOR":
        canonical_decision = "INCONCLUSIVE"

    r.decision = canonical_decision
    r.review_status = "RESOLVED"
    r.analyst_id = current_user.id
    r.analyst_notes = payload.analyst_notes.strip()
    r.action_taken = payload.action_taken.strip() if payload.action_taken else "NONE"
    r.reviewed_at = now
    r.updated_at = now

    # Emit Audit Event
    audit = AuditEvent(
        event_type="ANALYST_REVIEW_DECISION",
        actor_type="ANALYST",
        actor_id=current_user.id,
        entity_type="ANALYST_REVIEW",
        entity_id=r.id,
        event_data={
            "transaction_id": r.transaction_id,
            "decision": canonical_decision,
            "raw_decision": decision_input,
            "action_taken": r.action_taken,
            "analyst_username": current_user.username,
            "analyst_id": current_user.id,
            "timestamp": now.isoformat()
        },
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(r)

    enriched = _enrich_review_response(r, db, include_history=True)
    return {
        "review": enriched,
        "message": f"Review case '{r.id}' marked as {canonical_decision} by {current_user.full_name}."
    }
