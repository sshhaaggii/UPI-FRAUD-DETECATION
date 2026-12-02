from typing import Dict, Any, List, Tuple
from sqlalchemy.orm import Session
from app.models.rule import RuleDefinition

DEFAULT_RULES = [
    {
        "rule_code": "RULE_VELOCITY_10M",
        "rule_name": "Rapid Burst Velocity",
        "description": "Triggered when 3 or more transactions occur within a 10-minute window",
        "category": "VELOCITY",
        "score_impact": 30.0,
        "parameters": {"threshold": 3},
        "is_active": True
    },
    {
        "rule_code": "RULE_NEW_DEVICE_HIGH_VAL",
        "rule_name": "New Device High Value Transfer",
        "description": "Triggered when transaction exceeds ₹15,000 from an unrecognized device",
        "category": "DEVICE",
        "score_impact": 25.0,
        "parameters": {"min_amount": 15000.0},
        "is_active": True
    },
    {
        "rule_code": "RULE_GEO_ANOMALY",
        "rule_name": "Geographic Origin Mismatch",
        "description": "Triggered when transaction location differs from sender's primary registered city",
        "category": "GEOGRAPHY",
        "score_impact": 15.0,
        "parameters": {},
        "is_active": True
    },
    {
        "rule_code": "RULE_AMOUNT_SPIKE",
        "rule_name": "Abnormal Spending Spike",
        "description": "Triggered when amount is more than 4x the user's historical 30-day average",
        "category": "AMOUNT",
        "score_impact": 25.0,
        "parameters": {"ratio_threshold": 4.0},
        "is_active": True
    },
    {
        "rule_code": "RULE_FLAGGED_BENEFICIARY",
        "rule_name": "High-Risk / Reported Beneficiary VPA",
        "description": "Triggered when recipient UPI handle is flagged in the fraud/mule registry",
        "category": "BLACKLIST",
        "score_impact": 40.0,
        "parameters": {},
        "is_active": True
    },
    {
        "rule_code": "RULE_NIGHT_HIGH_VAL",
        "rule_name": "Off-Hours High Value Drainage",
        "description": "Triggered when transaction > ₹25,000 occurs between 1:00 AM and 5:00 AM",
        "category": "TEMPORAL",
        "score_impact": 20.0,
        "parameters": {"hours": [1, 2, 3, 4, 5], "min_amount": 25000.0},
        "is_active": True
    }
]


def seed_default_rules_if_empty(db: Session):
    existing_count = db.query(RuleDefinition).count()
    if existing_count == 0:
        for r in DEFAULT_RULES:
            rule_obj = RuleDefinition(
                rule_code=r["rule_code"],
                rule_name=r["rule_name"],
                description=r["description"],
                category=r["category"],
                score_impact=r["score_impact"],
                parameters=r["parameters"],
                is_active=r["is_active"]
            )
            db.add(rule_obj)
        db.commit()


def evaluate_heuristic_rules(features: Dict[str, Any], db: Session) -> Tuple[List[Dict[str, Any]], float]:
    """
    Evaluates all active rules in the database against the given transaction features.
    Returns (list_of_triggered_rule_details, total_rule_score_points).
    """
    seed_default_rules_if_empty(db)
    active_rules = db.query(RuleDefinition).filter(RuleDefinition.is_active == True).all()

    triggered = []
    total_rule_points = 0.0

    amount = float(features.get("amount", 0.0))
    avg_amt = float(features.get("sender_avg_amount_30d", 1500.0))
    ratio = float(features.get("amount_to_avg_ratio", amount / max(avg_amt, 1.0)))
    vel_10m = int(features.get("txn_velocity_10m", 0))
    hour = int(features.get("hour_of_day", 12))
    dev_changed = int(features.get("device_changed", 0))
    loc_changed = int(features.get("location_changed", 0))
    rcv_flag = int(features.get("receiver_risk_flag", 0))

    for rule in active_rules:
        code = rule.rule_code
        matched = False
        desc = ""

        if code == "RULE_VELOCITY_10M":
            thresh = rule.parameters.get("threshold", 3)
            if vel_10m >= thresh:
                matched = True
                desc = f"Transaction velocity in 10m is {vel_10m} (>= {thresh} threshold)"

        elif code == "RULE_NEW_DEVICE_HIGH_VAL":
            min_amt = rule.parameters.get("min_amount", 15000.0)
            if dev_changed == 1 and amount >= min_amt:
                matched = True
                desc = f"New unrecognized device with amount ₹{amount:,.2f} (>= ₹{min_amt:,.2f})"

        elif code == "RULE_GEO_ANOMALY":
            if loc_changed == 1:
                matched = True
                desc = f"Location changed from primary registered city to {features.get('city', 'Unknown')}"

        elif code == "RULE_AMOUNT_SPIKE":
            r_thresh = rule.parameters.get("ratio_threshold", 4.0)
            if ratio >= r_thresh:
                matched = True
                desc = f"Amount is {ratio:.1f}x higher than 30-day average of ₹{avg_amt:,.2f}"

        elif code == "RULE_FLAGGED_BENEFICIARY":
            if rcv_flag == 1 or "mule" in str(features.get("receiver_vpa", "")).lower():
                matched = True
                desc = f"Recipient {features.get('receiver_vpa')} is flagged in the fraud/mule registry"

        elif code == "RULE_NIGHT_HIGH_VAL":
            target_hours = rule.parameters.get("hours", [1, 2, 3, 4, 5])
            min_amt = rule.parameters.get("min_amount", 25000.0)
            if hour in target_hours and amount >= min_amt:
                matched = True
                desc = f"High value transfer (₹{amount:,.2f}) initiated at {hour:02d}:00 off-peak hours"

        if matched:
            impact = rule.score_impact
            triggered.append({
                "rule_code": rule.rule_code,
                "rule_name": rule.rule_name,
                "impact": impact,
                "description": desc or rule.description
            })
            total_rule_points += impact

    return triggered, total_rule_points
