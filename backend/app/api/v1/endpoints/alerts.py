from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_db
from app.models.alert import FraudAlert
from app.models.risk_assessment import RiskAssessment
from app.models.transaction import Transaction
from app.schemas.alert import AlertResponse, AlertStatusUpdate

router = APIRouter()


@router.get("/", response_model=List[AlertResponse])
def get_alerts(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    List fraud alerts with enriched transaction data.
    """
    query = db.query(FraudAlert)
    if status:
        query = query.filter(FraudAlert.status == status)

    alerts = query.order_by(desc(FraudAlert.created_at)).limit(limit).all()

    enriched_results = []
    for alert in alerts:
        assessment = db.query(RiskAssessment).filter(RiskAssessment.id == alert.risk_assessment_id).first()
        txn = None
        if assessment:
            txn = db.query(Transaction).filter(Transaction.id == assessment.transaction_id).first()

        enriched_results.append({
            "id": alert.id,
            "risk_assessment_id": alert.risk_assessment_id,
            "severity": alert.severity,
            "status": alert.status,
            "analyst_notes": alert.analyst_notes,
            "created_at": alert.created_at,
            "resolved_at": alert.resolved_at,
            "risk_score": assessment.risk_score if assessment else None,
            "risk_tier": assessment.risk_tier if assessment else None,
            "transaction_details": {
                "id": txn.id if txn else None,
                "sender_vpa": txn.sender_vpa if txn else "",
                "receiver_vpa": txn.receiver_vpa if txn else "",
                "amount": txn.amount if txn else 0.0,
                "channel": txn.channel if txn else "",
                "city": txn.city if txn else "",
                "status": txn.status if txn else "",
                "scenario_type": txn.scenario_type if txn else ""
            } if txn else None
        })

    return enriched_results


@router.patch("/{alert_id}/status", response_model=AlertResponse)
def update_alert_status(
    alert_id: str,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db)
):
    """
    Update fraud alert investigation status (e.g., CONFIRMED_FRAUD, FALSE_POSITIVE).
    """
    alert = db.query(FraudAlert).filter(FraudAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = payload.status
    if payload.analyst_notes:
        alert.analyst_notes = payload.analyst_notes

    if payload.status in ["CONFIRMED_FRAUD", "FALSE_POSITIVE", "RESOLVED"]:
        alert.resolved_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(alert)

    assessment = db.query(RiskAssessment).filter(RiskAssessment.id == alert.risk_assessment_id).first()
    txn = db.query(Transaction).filter(Transaction.id == assessment.transaction_id).first() if assessment else None

    return {
        "id": alert.id,
        "risk_assessment_id": alert.risk_assessment_id,
        "severity": alert.severity,
        "status": alert.status,
        "analyst_notes": alert.analyst_notes,
        "created_at": alert.created_at,
        "resolved_at": alert.resolved_at,
        "risk_score": assessment.risk_score if assessment else None,
        "risk_tier": assessment.risk_tier if assessment else None,
        "transaction_details": {
            "id": txn.id if txn else None,
            "sender_vpa": txn.sender_vpa if txn else "",
            "receiver_vpa": txn.receiver_vpa if txn else "",
            "amount": txn.amount if txn else 0.0,
            "channel": txn.channel if txn else "",
            "city": txn.city if txn else "",
            "status": txn.status if txn else "",
            "scenario_type": txn.scenario_type if txn else ""
        } if txn else None
    }
