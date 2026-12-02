"""
Explainability Engine for UPI Fraud Risk Scoring.
Deconstructs model predictions into human-readable feature contributions
and maps top risk drivers to stable reason codes.
"""

from typing import Dict, Any, List, Optional
import numpy as np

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
    "RC_NEW_ACCOUNT_BURST": {
        "code": "RC_NEW_ACCOUNT_BURST",
        "category": "ACCOUNT",
        "description": "Recently opened account (< 14 days) exhibiting burst transaction velocity",
        "severity": "HIGH"
    },
    "RC_MODEL_PROB_ELEVATED": {
        "code": "RC_MODEL_PROB_ELEVATED",
        "category": "MACHINE_LEARNING",
        "description": "Machine learning gradient boosting model signaled elevated anomaly probability",
        "severity": "MEDIUM"
    }
}


def compute_linear_log_odds_contributions(
    features_dict: Dict[str, Any],
    coefficients_dict: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Computes exact log-odds contributions (weight * scaled_feature) for Logistic Regression.
    Positive values push fraud log-odds up; negative values reduce it.
    """
    contributions = []
    weights = coefficients_dict.get("coefficients", {})
    scaler_means = coefficients_dict.get("scaler_mean", {})
    scaler_scales = coefficients_dict.get("scaler_scale", {})

    for feat_name, weight in weights.items():
        raw_val = float(features_dict.get(feat_name, 0.0))
        mean_val = float(scaler_means.get(feat_name, 0.0))
        scale_val = float(scaler_scales.get(feat_name, 1.0))
        scaled_val = (raw_val - mean_val) / max(scale_val, 1e-6)
        log_odds_impact = weight * scaled_val

        if log_odds_impact > 0.15:
            severity = "CRITICAL" if log_odds_impact > 1.5 else "HIGH" if log_odds_impact > 0.8 else "MEDIUM"
            contributions.append({
                "feature": feat_name,
                "log_odds_contribution": round(log_odds_impact, 4),
                "weight": round(weight, 4),
                "scaled_value": round(scaled_val, 3),
                "impact": severity,
                "description": f"Feature '{feat_name}' increased fraud log-odds by +{log_odds_impact:.2f}"
            })

    contributions.sort(key=lambda x: x["log_odds_contribution"], reverse=True)
    return contributions


def extract_heuristic_risk_factors(input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Deconstructs transaction features into high-level human explainable risk factors.
    Used for the explainable UI dashboard and audit trail.
    """
    factors = []

    amount = float(input_data.get("amount", 0.0))
    avg_amt = float(input_data.get("sender_avg_amount_30d", 1500.0))
    ratio = float(input_data.get("amount_to_avg_ratio", amount / max(avg_amt, 1.0)))
    vel_10m = int(input_data.get("txn_velocity_10m", 0))
    vel_1h = int(input_data.get("txn_velocity_1h", 0))
    hour = int(input_data.get("hour_of_day", 12))
    dev_changed = int(input_data.get("device_changed", 0))
    loc_changed = int(input_data.get("location_changed", 0))
    rcv_flag = int(input_data.get("receiver_risk_flag", 0))
    new_rec = int(input_data.get("is_new_recipient", 0))
    account_age = int(input_data.get("account_age_days", 365))

    if ratio >= 4.0:
        factors.append({
            "feature": "Amount Deviation Spike",
            "impact": "CRITICAL" if ratio >= 10.0 else "HIGH",
            "description": f"Transfer amount ₹{amount:,.2f} is {ratio:.1f}x higher than 30-day baseline average (₹{avg_amt:,.2f})"
        })

    if vel_10m >= 3:
        factors.append({
            "feature": "Burst Velocity",
            "impact": "CRITICAL" if vel_10m >= 5 else "HIGH",
            "description": f"{vel_10m} transactions initiated within 10-minute window (Threshold: 3)"
        })

    if rcv_flag == 1:
        factors.append({
            "feature": "Quarantined Mule Handle",
            "impact": "CRITICAL",
            "description": "Beneficiary VPA handle is actively blacklisted in mule/fraud account quarantine registry"
        })

    if dev_changed == 1 and amount >= 15000.0:
        factors.append({
            "feature": "Unrecognized Device Transfer",
            "impact": "HIGH",
            "description": f"Transfer of ₹{amount:,.2f} executed from an unrecognized hardware device token"
        })

    if loc_changed == 1:
        factors.append({
            "feature": "Geographic Leap Anomaly",
            "impact": "HIGH",
            "description": f"Originating city differs from user registered baseline ({input_data.get('city', 'Unknown')})"
        })

    if hour in [1, 2, 3, 4, 5] and amount >= 25000.0:
        factors.append({
            "feature": "Off-Hours High Value Drain",
            "impact": "HIGH",
            "description": f"High value transfer (₹{amount:,.2f}) initiated at {hour:02d}:00 off-peak hours"
        })

    if account_age < 14 and vel_10m >= 2:
        factors.append({
            "feature": "New Account Burst Velocity",
            "impact": "HIGH",
            "description": f"Recently created account ({account_age} days old) initiating repeated rapid transfers"
        })

    if new_rec == 1 and ratio >= 2.5:
        factors.append({
            "feature": "First-Time Payee Outlier",
            "impact": "MEDIUM",
            "description": "First-time transfer to an unverified beneficiary handle with elevated amount"
        })

    return factors
