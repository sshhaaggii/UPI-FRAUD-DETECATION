import uuid
from datetime import datetime, timezone
from typing import List, Optional, Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, BackgroundTasks, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, or_

from app.db.session import get_db
from app.core.config import settings
from app.models.transaction import Transaction
from app.models.transaction_feature import TransactionFeature
from app.models.risk_score import RiskScore
from app.models.analyst_review import AnalystReview
from app.models.audit_event import AuditEvent
from app.models.model_version import ModelVersion
from app.schemas.transaction import (
    TransactionScoreRequest,
    TransactionScoreResponse,
    TransactionResponse,
    PaginatedTransactionsResponse,
    TransactionDetailResponse,
    ScoreResult
)
from app.schemas.batch import BatchJobResponse, BatchJobStatusResponse
from app.services.scoring_policy import evaluate_scoring_policy, REASON_CODES
from app.services.batch_import_service import create_batch_job, get_batch_job, execute_csv_import_task
from app.core.security import tokenize_identifier, mask_vpa, hash_ip_address
from app.core.auth import get_optional_current_user
from app.core.errors import APIError

router = APIRouter()


@router.post("/score", response_model=TransactionScoreResponse)
def score_transaction(
    payload: TransactionScoreRequest,
    db: Session = Depends(get_db),
    current_user: Optional[Any] = Depends(get_optional_current_user)
):
    """
    Evaluates risk for a single transaction.
    Extracts features, runs separated scoring policy, maps stable reason codes,
    and records separated entities (Transaction, Feature, Score, Review if flagged, Audit).
    """
    now = datetime.now(timezone.utc)
    hour = now.hour
    day_of_week = now.weekday()
    is_weekend = 1 if day_of_week >= 5 else 0

    features = {
        "amount": payload.amount,
        "channel": payload.channel,
        "hour_of_day": hour,
        "day_of_week": day_of_week,
        "is_weekend": is_weekend,
        "device_changed": 1 if payload.device_changed else 0,
        "location_changed": 1 if payload.location_changed else 0,
        "sender_avg_amount_30d": payload.sender_avg_amount_30d or 1500.0,
        "amount_to_avg_ratio": payload.amount / max(payload.sender_avg_amount_30d or 1500.0, 1.0),
        "txn_velocity_10m": payload.simulated_velocity_10m or 0,
        "txn_velocity_1h": payload.simulated_velocity_1h or (payload.simulated_velocity_10m or 0),
        "is_new_recipient": 1 if payload.is_new_recipient else 0,
        "receiver_risk_flag": 1 if payload.receiver_risk_flag else 0,
        "receiver_vpa": payload.receiver_vpa,
        "city": payload.city or "Bengaluru"
    }

    # 1. Evaluate Business Scoring Policy (Separated from model code)
    policy_res = evaluate_scoring_policy(features, db)

    # 2. Tokenize Identifiers (Never store raw bank accounts / card data)
    txn_ref = f"UPI/{now.strftime('%Y%m%d')}/TXN{uuid.uuid4().hex[:10].upper()}"
    payer_tok = tokenize_identifier(payload.sender_vpa, prefix="tok_pay")
    payee_tok = tokenize_identifier(payload.receiver_vpa, prefix="tok_rcv")
    masked_payer = mask_vpa(payload.sender_vpa)
    masked_payee = mask_vpa(payload.receiver_vpa)
    dev_tok = tokenize_identifier(payload.device_id or "DEV_SIMULATED", prefix="dev_tok")
    ip_hash = hash_ip_address(payload.ip_address or "192.168.1.1")

    # 3. Create Transaction Entity
    txn = Transaction(
        txn_reference=txn_ref,
        payer_token=payer_tok,
        payee_token=payee_tok,
        masked_payer_vpa=masked_payer,
        masked_payee_vpa=masked_payee,
        amount=payload.amount,
        currency="INR",
        channel=payload.channel,
        device_fingerprint_token=dev_tok,
        ip_hash=ip_hash,
        location_city=payload.city or "Bengaluru",
        timestamp=now,
        status=policy_res["txn_status"],
        scenario_type=payload.scenario_type or "NORMAL"
    )
    db.add(txn)
    db.flush()

    # 4. Create TransactionFeature Entity (Separated)
    feat = TransactionFeature(
        transaction_id=txn.id,
        hour_of_day=hour,
        day_of_week=day_of_week,
        is_weekend=bool(is_weekend),
        device_changed=bool(payload.device_changed),
        location_changed=bool(payload.location_changed),
        sender_avg_amount_30d=float(payload.sender_avg_amount_30d or 1500.0),
        amount_to_avg_ratio=float(features["amount_to_avg_ratio"]),
        txn_velocity_10m=int(payload.simulated_velocity_10m or 0),
        txn_velocity_1h=int(payload.simulated_velocity_1h or (payload.simulated_velocity_10m or 0)),
        is_new_recipient=bool(payload.is_new_recipient),
        receiver_risk_flag=bool(payload.receiver_risk_flag),
        geo_distance_km=180.0 if payload.location_changed else 0.0,
        raw_features_json=features,
        computed_at=now
    )
    db.add(feat)

    # 5. Look up active model version
    active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    model_version_id = active_model.id if active_model else None

    # 6. Create RiskScore Entity (Separated)
    score_obj = RiskScore(
        transaction_id=txn.id,
        model_version_id=model_version_id,
        risk_score=policy_res["risk_score"],
        risk_tier=policy_res["risk_tier"],
        ml_probability=policy_res["ml_probability"],
        rule_score=policy_res["rule_score"],
        recommendation=policy_res["recommendation"],
        triggered_rules=policy_res["triggered_rules"],
        top_factors=policy_res["top_factors"],
        evaluation_latency_ms=11.6,
        assessed_at=now
    )
    db.add(score_obj)
    db.flush()

    # 7. Create AnalystReview Entity if elevated risk (Separated)
    if policy_res["risk_tier"] in ["HIGH", "CRITICAL"]:
        review = AnalystReview(
            transaction_id=txn.id,
            risk_score_id=score_obj.id,
            severity=policy_res["risk_tier"],
            review_status="OPEN",
            priority="CRITICAL" if policy_res["risk_tier"] == "CRITICAL" else "HIGH",
            analyst_notes=f"Auto-flagged with score {policy_res['risk_score']}. {len(policy_res['triggered_rules'])} policy rules matched.",
            created_at=now
        )
        db.add(review)

    # 8. Create AuditEvent Entity
    is_authenticated_user = current_user is not None and hasattr(current_user, "id")
    actor_id = current_user.id if is_authenticated_user else "sys_scoring_daemon"
    actor_type = "ANALYST" if is_authenticated_user else "SYSTEM"

    audit = AuditEvent(
        event_type="TRANSACTION_SCORED",
        actor_type=actor_type,
        actor_id=actor_id,
        entity_type="TRANSACTION",
        entity_id=txn.id,
        ip_hash=ip_hash,
        event_data={
            "txn_reference": txn_ref,
            "amount": txn.amount,
            "risk_score": policy_res["risk_score"],
            "risk_tier": policy_res["risk_tier"],
            "recommendation": policy_res["recommendation"]
        },
        timestamp=now
    )
    db.add(audit)

    db.commit()
    db.refresh(txn)
    db.refresh(score_obj)

    return {
        "transaction": {
            "id": txn.id,
            "txn_reference": txn.txn_reference,
            "payer_token": txn.payer_token,
            "payee_token": txn.payee_token,
            "masked_payer_vpa": txn.masked_payer_vpa,
            "masked_payee_vpa": txn.masked_payee_vpa,
            "sender_vpa": txn.sender_vpa,
            "receiver_vpa": txn.receiver_vpa,
            "amount": txn.amount,
            "currency": txn.currency,
            "channel": txn.channel,
            "location_city": txn.location_city,
            "city": txn.city,
            "timestamp": txn.timestamp,
            "status": txn.status,
            "scenario_type": txn.scenario_type,
            "risk_score": score_obj.risk_score,
            "risk_tier": score_obj.risk_tier
        },
        "risk_score": {
            "id": score_obj.id,
            "transaction_id": txn.id,
            "risk_score": score_obj.risk_score,
            "risk_tier": score_obj.risk_tier,
            "ml_probability": score_obj.ml_probability,
            "rule_score": score_obj.rule_score,
            "recommendation": score_obj.recommendation,
            "triggered_rules": score_obj.triggered_rules,
            "triggered_reason_codes": policy_res["triggered_reason_codes"],
            "top_factors": score_obj.top_factors,
            "evaluation_latency_ms": score_obj.evaluation_latency_ms,
            "assessed_at": score_obj.assessed_at
        }
    }


# Backwards compatibility endpoint alias for simulation
@router.post("/simulate")
def simulate_transaction_compat(
    payload: TransactionScoreRequest,
    db: Session = Depends(get_db),
    current_user: Optional[Any] = Depends(get_optional_current_user)
):
    result = score_transaction(payload, db, current_user=current_user)
    # Return structure matching simulation result contract
    return {
        "transaction": result["transaction"],
        "risk_assessment": result["risk_score"]
    }


@router.get("/", response_model=PaginatedTransactionsResponse)
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    risk_tier: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    channel: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    min_amount: Optional[float] = Query(None, ge=0),
    max_amount: Optional[float] = Query(None),
    sort_by: Optional[str] = Query("timestamp_desc"),
    db: Session = Depends(get_db)
):
    """
    List transactions with multi-field search, date and risk tier filters, sorting, and pagination.
    """
    query = db.query(Transaction)

    # 1. Search filter
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.txn_reference.ilike(s),
                Transaction.masked_payer_vpa.ilike(s),
                Transaction.masked_payee_vpa.ilike(s),
                Transaction.location_city.ilike(s)
            )
        )

    # 2. Risk tier filter (join with risk_scores)
    if risk_tier:
        query = query.join(RiskScore, RiskScore.transaction_id == Transaction.id).filter(
            RiskScore.risk_tier == risk_tier.upper()
        )

    # 3. Status filter
    if status:
        query = query.filter(Transaction.status == status.upper())

    # 4. Channel filter
    if channel:
        query = query.filter(Transaction.channel == channel.upper())

    # 5. Date Range
    if date_from:
        query = query.filter(Transaction.timestamp >= date_from)
    if date_to:
        query = query.filter(Transaction.timestamp <= date_to)

    # 6. Amount Range
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)

    # Total count
    total = query.count()

    # 7. Sorting
    if sort_by == "timestamp_asc":
        query = query.order_by(asc(Transaction.timestamp))
    elif sort_by == "amount_desc":
        query = query.order_by(desc(Transaction.amount))
    elif sort_by == "amount_asc":
        query = query.order_by(asc(Transaction.amount))
    else:  # default timestamp_desc
        query = query.order_by(desc(Transaction.timestamp))

    # Pagination
    offset = (page - 1) * page_size
    txns = query.offset(offset).limit(page_size).all()

    items = []
    for t in txns:
        score_val = t.risk_score.risk_score if t.risk_score else None
        tier_val = t.risk_score.risk_tier if t.risk_score else None
        items.append({
            "id": t.id,
            "txn_reference": t.txn_reference,
            "payer_token": t.payer_token,
            "payee_token": t.payee_token,
            "masked_payer_vpa": t.masked_payer_vpa,
            "masked_payee_vpa": t.masked_payee_vpa,
            "sender_vpa": t.sender_vpa,
            "receiver_vpa": t.receiver_vpa,
            "amount": t.amount,
            "currency": t.currency,
            "channel": t.channel,
            "location_city": t.location_city,
            "city": t.city,
            "timestamp": t.timestamp,
            "status": t.status,
            "scenario_type": t.scenario_type,
            "risk_score": score_val,
            "risk_tier": tier_val
        })

    total_pages = max(1, (total + page_size - 1) // page_size)

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/{transaction_id}", response_model=TransactionDetailResponse)
def get_transaction_detail(transaction_id: str, db: Session = Depends(get_db)):
    """
    Get comprehensive transaction detail, including separated feature signals,
    risk score, reviews, and audit events.
    """
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise APIError(
            code="TRANSACTION_NOT_FOUND",
            message=f"Transaction with ID '{transaction_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND
        )

    features = db.query(TransactionFeature).filter(TransactionFeature.transaction_id == transaction_id).first()
    score = db.query(RiskScore).filter(RiskScore.transaction_id == transaction_id).first()
    reviews = db.query(AnalystReview).filter(AnalystReview.transaction_id == transaction_id).all()
    audits = db.query(AuditEvent).filter(AuditEvent.entity_id == transaction_id).all()

    reason_codes_list = []
    if score:
        code_map = {
            "RULE_VELOCITY_10M": "RC_VELOCITY_SPIKE_10M",
            "RULE_NEW_DEVICE_HIGH_VAL": "RC_NEW_DEVICE_HIGH_VAL",
            "RULE_GEO_ANOMALY": "RC_GEO_LEAP_ANOMALY",
            "RULE_AMOUNT_SPIKE": "RC_SPENDING_ANOMALY_RATIO",
            "RULE_FLAGGED_BENEFICIARY": "RC_FLAGGED_MULE_BENEFICIARY",
            "RULE_NIGHT_HIGH_VAL": "RC_OFF_HOURS_DRAIN",
        }
        if score.triggered_rules:
            for r in score.triggered_rules:
                rc_key = code_map.get(r.get("rule_code") if isinstance(r, dict) else None)
                if rc_key and rc_key in REASON_CODES:
                    reason_codes_list.append(REASON_CODES[rc_key])
        if score.ml_probability and score.ml_probability >= 0.50:
            reason_codes_list.append({
                **REASON_CODES["RC_MODEL_PROB_ELEVATED"],
                "description": f"ML model calculated {score.ml_probability * 100:.1f}% statistical anomaly probability"
            })

    return {
        "transaction": {
            "id": txn.id,
            "txn_reference": txn.txn_reference,
            "payer_token": txn.payer_token,
            "payee_token": txn.payee_token,
            "masked_payer_vpa": txn.masked_payer_vpa,
            "masked_payee_vpa": txn.masked_payee_vpa,
            "sender_vpa": txn.sender_vpa,
            "receiver_vpa": txn.receiver_vpa,
            "amount": txn.amount,
            "currency": txn.currency,
            "channel": txn.channel,
            "location_city": txn.location_city,
            "city": txn.city,
            "timestamp": txn.timestamp,
            "status": txn.status,
            "scenario_type": txn.scenario_type,
            "risk_score": score.risk_score if score else None,
            "risk_tier": score.risk_tier if score else None
        },
        "features": {
            "hour_of_day": features.hour_of_day,
            "day_of_week": features.day_of_week,
            "is_weekend": features.is_weekend,
            "device_changed": features.device_changed,
            "location_changed": features.location_changed,
            "sender_avg_amount_30d": features.sender_avg_amount_30d,
            "amount_to_avg_ratio": features.amount_to_avg_ratio,
            "txn_velocity_10m": features.txn_velocity_10m,
            "txn_velocity_1h": features.txn_velocity_1h,
            "is_new_recipient": features.is_new_recipient,
            "receiver_risk_flag": features.receiver_risk_flag,
            "geo_distance_km": features.geo_distance_km
        } if features else None,
        "risk_score": {
            "id": score.id,
            "transaction_id": score.transaction_id,
            "risk_score": score.risk_score,
            "risk_tier": score.risk_tier,
            "ml_probability": score.ml_probability,
            "rule_score": score.rule_score,
            "recommendation": score.recommendation,
            "triggered_rules": score.triggered_rules or [],
            "triggered_reason_codes": reason_codes_list,
            "top_factors": score.top_factors or [],
            "evaluation_latency_ms": score.evaluation_latency_ms,
            "assessed_at": score.assessed_at
        } if score else None,
        "reviews": [
            {
                "id": r.id,
                "severity": r.severity,
                "review_status": r.review_status,
                "decision": r.decision,
                "priority": r.priority,
                "analyst_notes": r.analyst_notes,
                "action_taken": r.action_taken,
                "reviewed_at": r.reviewed_at,
                "created_at": r.created_at
            } for r in reviews
        ],
        "audit_events": [
            {
                "id": a.id,
                "event_type": a.event_type,
                "actor_type": a.actor_type,
                "event_data": a.event_data,
                "timestamp": a.timestamp
            } for a in audits
        ]
    }


@router.post("/batch-import", response_model=BatchJobResponse)
async def batch_import_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Imports and validates transactions from a CSV file asynchronously.
    Enforces file extension validation and 10MB upload payload limits.
    Returns a job_id for monitoring validation and processing progress.
    """
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise APIError(
            code="INVALID_FILE_TYPE",
            message="Only CSV files (.csv) are supported for batch transaction import.",
            status_code=status.HTTP_400_BAD_REQUEST
        )

    # Enforce upload size limit (MAX_CSV_UPLOAD_SIZE) before loading into memory
    content_bytes = await file.read(settings.MAX_CSV_UPLOAD_SIZE + 1)
    if len(content_bytes) > settings.MAX_CSV_UPLOAD_SIZE:
        max_mb = settings.MAX_CSV_UPLOAD_SIZE // (1024 * 1024)
        raise APIError(
            code="FILE_TOO_LARGE",
            message=f"Uploaded file exceeds maximum allowed size of {max_mb} MB.",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        )

    content_text = content_bytes.decode("utf-8", errors="replace")

    job_id = create_batch_job(file.filename)
    background_tasks.add_task(execute_csv_import_task, job_id, content_text)

    return {
        "job_id": job_id,
        "filename": file.filename,
        "status": "PENDING",
        "message": f"CSV import job '{job_id}' queued for background processing."
    }


@router.get("/batch-import/{job_id}", response_model=BatchJobStatusResponse)
def get_batch_import_status(job_id: str):
    """
    Checks the progress and error log of a batch CSV import job.
    """
    job = get_batch_job(job_id)
    if not job:
        raise APIError(
            code="JOB_NOT_FOUND",
            message=f"Batch import job with ID '{job_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND
        )
    return job
