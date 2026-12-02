"""
Scoring Policy & Decision Engine for UPI Transactions.
Separated strictly from ML model inference code.
Evaluates deterministic policy rules, attaches stable reason codes, and applies business thresholds.
"""

from typing import Dict, Any, List, Tuple
from sqlalchemy.orm import Session
from app.models.rule import RuleDefinition
from app.services.rules_evaluator import seed_default_rules_if_empty
from app.services.ml_service import ml_service
from app.core.config import settings

# Stable reason codes catalog with standardized identifiers and readable descriptions
REASON_CODES: Dict[str, Dict[str, Any]] = {
    "RC_VELOCITY_SPIKE_10M": {
        "code": "RC_VELOCITY_SPIKE_10M",
        "category": "VELOCITY",
        "description": "Rapid burst velocity: 3 or more transactions executed within 10 minutes",
        "severity": "CRITICAL"
    },
    "RC_NEW_DEVICE_HIGH_VAL": {
        "code": "RC_NEW_DEVICE_HIGH_VAL",
        "category": "DEVICE",
        "description": "High value transfer executed from an unrecognized device hardware token",
        "severity": "HIGH"
    },
    "RC_GEO_LEAP_ANOMALY": {
        "code": "RC_GEO_LEAP_ANOMALY",
        "category": "GEOGRAPHY",
        "description": "Geographic origin leap deviates substantially from primary registered city",
        "severity": "HIGH"
    },
    "RC_SPENDING_ANOMALY_RATIO": {
        "code": "RC_SPENDING_ANOMALY_RATIO",
        "category": "AMOUNT",
        "description": "Transaction amount is more than 4x higher than user 30-day baseline average",
        "severity": "HIGH"
    },
    "RC_FLAGGED_MULE_BENEFICIARY": {
        "code": "RC_FLAGGED_MULE_BENEFICIARY",
        "category": "BLACKLIST",
        "description": "Beneficiary UPI VPA handle is listed in the fraud/mule account quarantine registry",
        "severity": "CRITICAL"
    },
    "RC_OFF_HOURS_DRAIN": {
        "code": "RC_OFF_HOURS_DRAIN",
        "category": "TEMPORAL",
        "description": "High value transfer initiated during dormant off-peak hours (1:00 AM - 5:00 AM)",
        "severity": "HIGH"
    },
    "RC_MODEL_PROB_ELEVATED": {
        "code": "RC_MODEL_PROB_ELEVATED",
        "category": "MACHINE_LEARNING",
        "description": "Machine learning gradient boosting model signaled elevated anomaly probability",
        "severity": "MEDIUM"
    }
}


def evaluate_scoring_policy(features: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """
    Core business policy evaluator.
    Combines model probability inferences with deterministic rules and maps
    triggers to stable reason codes, risk tiers, and action recommendations.
    """
    seed_default_rules_if_empty(db)
    active_rules = db.query(RuleDefinition).filter(RuleDefinition.is_active == True).all()

    # 1. Run Machine Learning Model Inference (Separated from business policy)
    ml_prob = ml_service.predict_fraud_probability(features)
    ml_points = ml_prob * 100.0

    # 2. Evaluate Deterministic Business Rules
    amount = float(features.get("amount", 0.0))
    avg_amt = float(features.get("sender_avg_amount_30d", 1500.0))
    ratio = float(features.get("amount_to_avg_ratio", amount / max(avg_amt, 1.0)))
    vel_10m = int(features.get("txn_velocity_10m", 0))
    hour = int(features.get("hour_of_day", 12))
    dev_changed = int(features.get("device_changed", 0))
    loc_changed = int(features.get("location_changed", 0))
    rcv_flag = int(features.get("receiver_risk_flag", 0))
    receiver_vpa = str(features.get("receiver_vpa", "")).lower()

    triggered_rules = []
    triggered_reason_codes = []
    total_rule_points = 0.0

    for rule in active_rules:
        code = rule.rule_code
        matched = False
        reason_key = None
        desc = ""

        if code == "RULE_VELOCITY_10M":
            thresh = rule.parameters.get("threshold", 3)
            if vel_10m >= thresh:
                matched = True
                reason_key = "RC_VELOCITY_SPIKE_10M"
                desc = f"{vel_10m} transactions initiated within 10-minute window (Threshold: {thresh})"

        elif code == "RULE_NEW_DEVICE_HIGH_VAL":
            min_amt = rule.parameters.get("min_amount", 15000.0)
            if dev_changed == 1 and amount >= min_amt:
                matched = True
                reason_key = "RC_NEW_DEVICE_HIGH_VAL"
                desc = f"New unrecognized device token with transfer amount ₹{amount:,.2f}"

        elif code == "RULE_GEO_ANOMALY":
            if loc_changed == 1:
                matched = True
                reason_key = "RC_GEO_LEAP_ANOMALY"
                desc = f"Originating city differs from user registered baseline ({features.get('city', 'Unknown')})"

        elif code == "RULE_AMOUNT_SPIKE":
            r_thresh = rule.parameters.get("ratio_threshold", 4.0)
            if ratio >= r_thresh:
                matched = True
                reason_key = "RC_SPENDING_ANOMALY_RATIO"
                desc = f"Amount is {ratio:.1f}x higher than 30-day average of ₹{avg_amt:,.2f}"

        elif code == "RULE_FLAGGED_BENEFICIARY":
            if rcv_flag == 1 or "mule" in receiver_vpa or "lottery" in receiver_vpa:
                matched = True
                reason_key = "RC_FLAGGED_MULE_BENEFICIARY"
                desc = f"Beneficiary handle is flagged in the fraud/mule registry"

        elif code == "RULE_NIGHT_HIGH_VAL":
            target_hours = rule.parameters.get("hours", [1, 2, 3, 4, 5])
            min_amt = rule.parameters.get("min_amount", 25000.0)
            if hour in target_hours and amount >= min_amt:
                matched = True
                reason_key = "RC_OFF_HOURS_DRAIN"
                desc = f"High-value transfer (₹{amount:,.2f}) initiated at {hour:02d}:00 off-peak hours"

        if matched:
            impact = rule.score_impact
            triggered_rules.append({
                "rule_code": rule.rule_code,
                "rule_name": rule.rule_name,
                "impact": impact,
                "description": desc or rule.description
            })
            total_rule_points += impact
            if reason_key and reason_key in REASON_CODES:
                triggered_reason_codes.append(REASON_CODES[reason_key])

    # 3. Model Signal Attachment
    if ml_prob >= 0.50:
        triggered_reason_codes.append({
            **REASON_CODES["RC_MODEL_PROB_ELEVATED"],
            "description": f"ML model calculated {ml_prob * 100:.1f}% statistical anomaly probability"
        })

    # 4. Composite Risk Aggregator
    # Weighted Blend: 50% ML Model Probability + 50% Rule Impact
    raw_combined = (0.50 * ml_points) + (0.50 * total_rule_points)

    # Policy Override Floors: High ML probability or flagged mule accounts mandate elevated risk
    if ml_prob >= 0.85 or any(r["rule_code"] == "RULE_FLAGGED_BENEFICIARY" for r in triggered_rules):
        raw_combined = max(raw_combined, 85.0)

    final_risk_score = round(min(max(raw_combined, 0.0), 100.0), 1)

    # 5. Risk Tier Assignment
    if final_risk_score < 30.0:
        risk_tier = "LOW"
    elif final_risk_score < 60.0:
        risk_tier = "MEDIUM"
    elif final_risk_score < 80.0:
        risk_tier = "HIGH"
    else:
        risk_tier = "CRITICAL"

    # 6. Policy Recommendation & Action
    if final_risk_score < settings.THRESHOLD_ALLOW:
        recommendation = "ALLOW"
        txn_status = "APPROVED"
    elif final_risk_score < settings.THRESHOLD_CHALLENGE:
        recommendation = "CHALLENGE_OTP"
        txn_status = "CHALLENGED_OTP"
    else:
        recommendation = "BLOCK"
        txn_status = "BLOCKED"

    # 7. Extract Feature Explainability
    top_factors = ml_service.get_contributions(features)

    return {
        "risk_score": final_risk_score,
        "risk_tier": risk_tier,
        "ml_probability": ml_prob,
        "rule_score": total_rule_points,
        "recommendation": recommendation,
        "txn_status": txn_status,
        "triggered_rules": triggered_rules,
        "triggered_reason_codes": triggered_reason_codes,
        "top_factors": top_factors
    }
