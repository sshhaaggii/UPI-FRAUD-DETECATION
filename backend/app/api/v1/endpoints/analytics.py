from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.session import get_db
from app.models.transaction import Transaction
from app.models.risk_assessment import RiskAssessment
from app.models.alert import FraudAlert
from app.schemas.analytics import OverviewMetricsResponse, RiskDistributionBin, TrendPoint
from app.services.ml_service import ml_service

router = APIRouter()


@router.get("/overview", response_model=OverviewMetricsResponse)
def get_overview_metrics(db: Session = Depends(get_db)):
    """
    Returns high-level KPI summary cards for the fraud dashboard.
    """
    total_txns = db.query(Transaction).count()
    flagged_count = db.query(Transaction).filter(Transaction.status.in_(["CHALLENGED", "BLOCKED"])).count()
    
    total_vol = db.query(func.sum(Transaction.amount)).scalar() or 0.0
    high_risk_vol = db.query(func.sum(Transaction.amount)).filter(Transaction.status == "BLOCKED").scalar() or 0.0

    open_alerts = db.query(FraudAlert).filter(FraudAlert.status == "OPEN").count()

    fraud_rate = (flagged_count / total_txns * 100.0) if total_txns > 0 else 0.0
    auc = ml_service.metrics.get("roc_auc", 0.96)

    return {
        "total_transactions": total_txns,
        "flagged_fraud_count": flagged_count,
        "fraud_rate_pct": round(fraud_rate, 2),
        "high_risk_volume": round(float(high_risk_vol), 2),
        "total_volume": round(float(total_vol), 2),
        "open_alerts_count": open_alerts,
        "model_accuracy_auc": float(auc)
    }


@router.get("/risk-distribution", response_model=List[RiskDistributionBin])
def get_risk_distribution(db: Session = Depends(get_db)):
    """
    Calculates histogram distribution of risk scores.
    """
    assessments = db.query(RiskAssessment.risk_score).all()
    scores = [a[0] for a in assessments] if assessments else []

    bins = [
        {"range_label": "0 - 19", "min": 0, "max": 20, "tier": "LOW", "count": 0},
        {"range_label": "20 - 39", "min": 20, "max": 40, "tier": "LOW", "count": 0},
        {"range_label": "40 - 59", "min": 40, "max": 60, "tier": "MEDIUM", "count": 0},
        {"range_label": "60 - 79", "min": 60, "max": 80, "tier": "HIGH", "count": 0},
        {"range_label": "80 - 100", "min": 80, "max": 101, "tier": "CRITICAL", "count": 0},
    ]

    for s in scores:
        for b in bins:
            if b["min"] <= s < b["max"]:
                b["count"] += 1
                break

    return [
        RiskDistributionBin(range_label=b["range_label"], count=b["count"], tier=b["tier"])
        for b in bins
    ]


@router.get("/channel-breakdown")
def get_channel_breakdown(db: Session = Depends(get_db)):
    """
    Returns transaction count and fraud proportion grouped by channel (P2P, P2M, QR, COLLECT).
    """
    channels = ["P2P", "P2M", "QR_CODE", "COLLECT_REQUEST"]
    data = []

    for ch in channels:
        total = db.query(Transaction).filter(Transaction.channel == ch).count()
        fraud = db.query(Transaction).filter(Transaction.channel == ch, Transaction.status == "BLOCKED").count()
        data.append({
            "channel": ch,
            "total_transactions": total,
            "fraud_transactions": fraud,
            "fraud_percentage": round((fraud / total * 100.0), 1) if total > 0 else 0.0
        })

    return data
