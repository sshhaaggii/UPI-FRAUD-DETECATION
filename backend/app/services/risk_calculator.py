from typing import Dict, Any, Tuple
from sqlalchemy.orm import Session
from app.services.ml_service import ml_service
from app.services.rules_evaluator import evaluate_heuristic_rules
from app.core.config import settings


def compute_hybrid_risk_score(features: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """
    Combines scikit-learn ML probability model and deterministic heuristic rules
    into an unified risk score [0, 100], risk tier, and action recommendation.
    """
    # 1. Run Machine Learning Inference
    ml_prob = ml_service.predict_fraud_probability(features)
    ml_points = ml_prob * 100.0  # scaled to 0-100

    # 2. Run Deterministic Heuristic Rules
    triggered_rules, rule_points = evaluate_heuristic_rules(features, db)

    # 3. Hybrid Weight Aggregation
    # 50% ML Model Probability + 50% Deterministic Rule Points
    # Clamped to range [0.0, 100.0]
    raw_combined = (0.50 * ml_points) + (0.50 * rule_points)

    # If critical rules or high ML probability, boost towards critical
    if ml_prob >= 0.85 or any(r["rule_code"] == "RULE_FLAGGED_BENEFICIARY" for r in triggered_rules):
        raw_combined = max(raw_combined, 85.0)

    final_risk_score = round(min(max(raw_combined, 0.0), 100.0), 1)

    # 4. Determine Risk Tier
    if final_risk_score < 30.0:
        risk_tier = "LOW"
    elif final_risk_score < 60.0:
        risk_tier = "MEDIUM"
    elif final_risk_score < 80.0:
        risk_tier = "HIGH"
    else:
        risk_tier = "CRITICAL"

    # 5. Recommendation & Transaction Status
    if final_risk_score < settings.THRESHOLD_ALLOW:
        recommendation = "ALLOW"
        txn_status = "APPROVED"
    elif final_risk_score < settings.THRESHOLD_CHALLENGE:
        recommendation = "CHALLENGE_OTP"
        txn_status = "CHALLENGED"
    else:
        recommendation = "BLOCK"
        txn_status = "BLOCKED"

    # 6. Extract Top Contributing Risk Factors
    top_factors = ml_service.get_contributions(features)

    return {
        "risk_score": final_risk_score,
        "risk_tier": risk_tier,
        "ml_probability": ml_prob,
        "recommendation": recommendation,
        "txn_status": txn_status,
        "triggered_rules": triggered_rules,
        "top_factors": top_factors
    }
