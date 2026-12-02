"""
Versioned Feature Definitions & Manifest for UPI Transaction Risk Scoring.
Feature Set Version: v1.0.0

STRICT DATA ISOLATION PRINCIPLE:
Every feature declared here must be strictly available at transaction authorization time.
No review outcomes, analyst dispositions, chargebacks, or post-facto dispute data
may ever be included in scoring feature definitions.
"""

from typing import Dict, List, Any

FEATURE_MANIFEST_VERSION = "v1.0.0"

NUMERICAL_FEATURES: List[str] = [
    "amount",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "device_changed",
    "location_changed",
    "sender_avg_amount_30d",
    "amount_to_avg_ratio",
    "txn_velocity_10m",
    "txn_velocity_1h",
    "is_new_recipient",
    "receiver_risk_flag",
    "account_age_days"
]

CATEGORICAL_FEATURES: List[str] = [
    "channel"
]

ALL_MODEL_FEATURES: List[str] = NUMERICAL_FEATURES + CATEGORICAL_FEATURES

FEATURE_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "name": "amount",
        "data_type": "float",
        "category": "AMOUNT",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Transaction transfer amount in Indian Rupees (INR).",
        "risk_signal": "Extremely high transfers carry elevated loss severity; evaluated in context with sender baseline."
    },
    {
        "name": "sender_avg_amount_30d",
        "data_type": "float",
        "category": "AMOUNT",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Sender's 30-day historical mean transaction amount computed over settled prior transfers.",
        "risk_signal": "Provides individual baseline reference to detect sudden balance drainage attempts."
    },
    {
        "name": "amount_to_avg_ratio",
        "data_type": "float",
        "category": "AMOUNT",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Ratio of current transaction amount to sender's 30-day baseline average.",
        "risk_signal": "Spikes exceeding 4x to 15x normal baseline strongly correlate with account takeover."
    },
    {
        "name": "txn_velocity_10m",
        "data_type": "integer",
        "category": "VELOCITY",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Number of payment attempts initiated from this payer token in the preceding 10 minutes.",
        "risk_signal": "Burst velocities (3+ in 10 mins) indicate automated draining scripts or rapid scam transfers."
    },
    {
        "name": "txn_velocity_1h",
        "data_type": "integer",
        "category": "VELOCITY",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Number of payment attempts initiated from this payer token in the preceding 1 hour.",
        "risk_signal": "Sustained high velocity confirms systematic balance exfiltration."
    },
    {
        "name": "device_changed",
        "data_type": "boolean",
        "category": "DEVICE",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "1 if client device fingerprint token differs from payer's primary registered device token; else 0.",
        "risk_signal": "First-time transfer from an unrecognized hardware device is a primary vector for credential theft."
    },
    {
        "name": "location_changed",
        "data_type": "boolean",
        "category": "GEOGRAPHY",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "1 if current transaction geo-location deviates from sender's primary registered city; else 0.",
        "risk_signal": "Geographic leap anomaly without prior travel pattern indicates remote account takeover."
    },
    {
        "name": "is_new_recipient",
        "data_type": "boolean",
        "category": "BENEFICIARY",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "1 if beneficiary VPA has never previously received funds from this payer token; else 0.",
        "risk_signal": "First-time payee transfers combined with elevated amounts represent high risk."
    },
    {
        "name": "receiver_risk_flag",
        "data_type": "boolean",
        "category": "BLACKLIST",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "1 if beneficiary handle is flagged in the fraud/mule account quarantine registry; else 0.",
        "risk_signal": "Direct match against active quarantine watchlist warrants immediate critical escalation."
    },
    {
        "name": "account_age_days",
        "data_type": "integer",
        "category": "ACCOUNT",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Sender UPI account registration age in days.",
        "risk_signal": "New accounts (< 14 days) exhibiting high amounts and burst velocity are frequently mule throwaways."
    },
    {
        "name": "hour_of_day",
        "data_type": "integer",
        "category": "TEMPORAL",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Hour of initiation in local time (0 - 23).",
        "risk_signal": "Off-peak dormant transfers (1:00 AM - 5:00 AM) feature significantly higher fraud rates."
    },
    {
        "name": "day_of_week",
        "data_type": "integer",
        "category": "TEMPORAL",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "Day of the week (0 = Monday, ..., 6 = Sunday).",
        "risk_signal": "Captures weekly cyclical variation in consumer vs fraudulent payment flows."
    },
    {
        "name": "is_weekend",
        "data_type": "boolean",
        "category": "TEMPORAL",
        "transform": "standard_scaler",
        "available_at_transaction_time": True,
        "description": "1 if day of week is Saturday or Sunday; else 0.",
        "risk_signal": "Weekend consumer spending profiles differ from weekday merchant payments."
    },
    {
        "name": "channel",
        "data_type": "categorical",
        "category": "CHANNEL",
        "transform": "one_hot_encoder",
        "available_at_transaction_time": True,
        "description": "UPI initiation channel: P2P (Peer-to-Peer), P2M (Peer-to-Merchant), QR_CODE, COLLECT_REQUEST.",
        "risk_signal": "Collect requests and QR scans to unknown handles exhibit distinct social-engineering fraud vectors."
    }
]


def get_feature_manifest() -> Dict[str, Any]:
    """
    Returns the complete, versioned feature manifest documenting all signals.
    """
    return {
        "version": FEATURE_MANIFEST_VERSION,
        "total_features": len(ALL_MODEL_FEATURES),
        "numerical_features_count": len(NUMERICAL_FEATURES),
        "categorical_features_count": len(CATEGORICAL_FEATURES),
        "numerical_features": NUMERICAL_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "all_features": ALL_MODEL_FEATURES,
        "features": FEATURE_DEFINITIONS,
        "isolation_guarantee": "All features are strictly pre-authorization transaction-time signals. Zero post-facto review or chargeback data."
    }
