"""
Synthetic Seed Data Generator for UPI Fraud Detection & Risk Scoring.
Populates realistic, tokenized/pseudonymous data with zero live banking integration
and zero real personal data.
"""

import random
import uuid
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.role import Role
from app.models.user import User
from app.models.model_version import ModelVersion
from app.models.rule import RuleDefinition
from app.models.transaction import Transaction
from app.models.transaction_feature import TransactionFeature
from app.models.risk_score import RiskScore
from app.models.analyst_review import AnalystReview
from app.models.audit_event import AuditEvent

from app.core.security import (
    hash_password,
    tokenize_identifier,
    mask_vpa,
    hash_ip_address
)
from app.services.rules_evaluator import seed_default_rules_if_empty
from app.services.risk_calculator import compute_hybrid_risk_score
from ml.dataset_generator import generate_synthetic_upi_dataset


def seed_database(db: Session, force: bool = False) -> dict:
    """
    Seeds database with initial roles, users, model version, heuristic rules,
    and a balanced set of realistic transactions (low, medium, high risk).
    """
    if not force and db.query(Transaction).count() > 0:
        return {"status": "SKIPPED", "message": "Database already contains records. Use force=True to re-seed."}

    now = datetime.now(timezone.utc)

    # 1. Seed Roles
    roles_data = [
        {"name": "ROLE_ADMIN", "desc": "Administrator with full system & user access"},
        {"name": "ROLE_ANALYST", "desc": "Fraud Analyst triaging flagged transactions and alerts"},
        {"name": "ROLE_SUPERVISOR", "desc": "Risk Operations Lead & Compliance Officer"},
        {"name": "ROLE_SYSTEM", "desc": "Automated scoring engine and background workers"}
    ]
    role_map = {}
    for r in roles_data:
        existing = db.query(Role).filter(Role.name == r["name"]).first()
        if not existing:
            role_obj = Role(name=r["name"], description=r["desc"], created_at=now)
            db.add(role_obj)
            db.flush()
            role_map[r["name"]] = role_obj
        else:
            role_map[r["name"]] = existing

    # 2. Seed Internal Users (with secure PBKDF2 hashes, NEVER plaintext)
    users_data = [
        {
            "username": "admin.ops",
            "full_name": "SecOps Admin (Synthetic)",
            "role": "ROLE_ADMIN",
            "password": "AdminDemoPassword@2026!"
        },
        {
            "username": "analyst.priya",
            "full_name": "Priya S. (Analyst Token #104)",
            "role": "ROLE_ANALYST",
            "password": "AnalystPriyaPass#2026"
        },
        {
            "username": "analyst.vikram",
            "full_name": "Vikram R. (Analyst Token #109)",
            "role": "ROLE_ANALYST",
            "password": "AnalystVikramPass#2026"
        },
        {
            "username": "supervisor.arun",
            "full_name": "Arun M. (Risk Manager #201)",
            "role": "ROLE_SUPERVISOR",
            "password": "SupervisorArunPass#2026"
        },
        {
            "username": "system.scorer",
            "full_name": "UPI Risk Scorer Daemon",
            "role": "ROLE_SYSTEM",
            "password": "SystemDaemonInternalPass#2026"
        }
    ]
    user_map = {}
    for u in users_data:
        existing_u = db.query(User).filter(User.username == u["username"]).first()
        if not existing_u:
            user_obj = User(
                username=u["username"],
                email_hash=tokenize_identifier(u["username"] + "@internal.test", prefix="eml"),
                hashed_password=hash_password(u["password"]),
                full_name=u["full_name"],
                role_id=role_map[u["role"]].id,
                is_active=True,
                created_at=now
            )
            db.add(user_obj)
            db.flush()
            user_map[u["username"]] = user_obj
        else:
            user_map[u["username"]] = existing_u

    # 3. Seed Model Version
    metrics_file = Path(__file__).resolve().parent.parent.parent / "ml" / "saved_models" / "model_metrics.json"
    metrics_data = {}
    if metrics_file.exists():
        try:
            with open(metrics_file, "r") as f:
                metrics_data = json.load(f)
        except Exception:
            pass

    model_ver = db.query(ModelVersion).filter(ModelVersion.version_tag == "v1.0.0-hgbc").first()
    if not model_ver:
        model_ver = ModelVersion(
            version_tag="v1.0.0-hgbc",
            algorithm_name="HistGradientBoostingClassifier + ColumnTransformer",
            description="Production candidate scikit-learn model trained on 30k synthetic Indian UPI transactions",
            training_dataset_size=metrics_data.get("total_trained_records", 30000),
            fraud_ratio=0.045,
            metrics=metrics_data if metrics_data else {
                "roc_auc": 0.9998,
                "pr_auc": 0.9985,
                "f1_score": 0.985,
                "precision": 0.982,
                "recall": 0.989
            },
            hyperparameters={
                "max_iter": 150,
                "learning_rate": 0.08,
                "max_depth": 6,
                "class_weight": "balanced"
            },
            feature_list=metrics_data.get("features", [
                "amount", "hour_of_day", "day_of_week", "is_weekend",
                "device_changed", "location_changed", "sender_avg_amount_30d",
                "amount_to_avg_ratio", "txn_velocity_10m", "txn_velocity_1h",
                "is_new_recipient", "receiver_risk_flag", "channel"
            ]),
            artifact_path="backend/ml/saved_models/upi_fraud_model.joblib",
            is_active=True,
            created_at=now
        )
        db.add(model_ver)
        db.flush()

    # 4. Seed Default Heuristic Rules
    seed_default_rules_if_empty(db)

    # 5. Seed Synthetic Transactions with Separate Feature, Score & Review Records
    print("Generating synthetic UPI transactions for database seeding...")
    raw_df = generate_synthetic_upi_dataset(num_records=75, fraud_ratio=0.20, random_seed=101)

    analysts = [user_map["analyst.priya"], user_map["analyst.vikram"]]
    seeded_txns = 0
    seeded_reviews = 0
    seeded_audits = 0

    for i, row in raw_df.iterrows():
        # Spread timestamps over the last 48 hours
        minutes_ago = random.randint(3, 48 * 60)
        txn_time = now - timedelta(minutes=minutes_ago)

        sender_vpa = str(row["sender_vpa"])
        receiver_vpa = str(row["receiver_vpa"])
        raw_device = f"DEV_{i+1000}"
        raw_ip = f"103.21.{random.randint(10, 99)}.{random.randint(2, 250)}"
        city = random.choice(["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai"])

        features_dict = {
            "amount": float(row["amount"]),
            "channel": str(row["channel"]),
            "hour_of_day": int(row["hour_of_day"]),
            "day_of_week": int(row["day_of_week"]),
            "is_weekend": int(row["is_weekend"]),
            "device_changed": int(row["device_changed"]),
            "location_changed": int(row["location_changed"]),
            "sender_avg_amount_30d": float(row["sender_avg_amount_30d"]),
            "amount_to_avg_ratio": float(row["amount_to_avg_ratio"]),
            "txn_velocity_10m": int(row["txn_velocity_10m"]),
            "txn_velocity_1h": int(row["txn_velocity_1h"]),
            "is_new_recipient": int(row["is_new_recipient"]),
            "receiver_risk_flag": int(row["receiver_risk_flag"]),
            "receiver_vpa": receiver_vpa,
            "city": city
        }

        # Compute risk score through the hybrid engine
        risk_result = compute_hybrid_risk_score(features_dict, db)

        # 5a. Create Transaction entity
        txn_ref = f"UPI/{txn_time.strftime('%Y%m%d')}/TXN{uuid.uuid4().hex[:10].upper()}"
        payer_tok = tokenize_identifier(sender_vpa, prefix="tok_pay")
        payee_tok = tokenize_identifier(receiver_vpa, prefix="tok_rcv")
        dev_tok = tokenize_identifier(raw_device, prefix="dev_tok")
        ip_hash = hash_ip_address(raw_ip)

        txn = Transaction(
            txn_reference=txn_ref,
            payer_token=payer_tok,
            payee_token=payee_tok,
            masked_payer_vpa=mask_vpa(sender_vpa),
            masked_payee_vpa=mask_vpa(receiver_vpa),
            amount=float(row["amount"]),
            currency="INR",
            channel=str(row["channel"]),
            device_fingerprint_token=dev_tok,
            ip_hash=ip_hash,
            location_city=city,
            timestamp=txn_time,
            status=risk_result["txn_status"],
            scenario_type=str(row.get("fraud_scenario", "NORMAL"))
        )
        db.add(txn)
        db.flush()

        # 5b. Create TransactionFeature entity (separate record)
        feat = TransactionFeature(
            transaction_id=txn.id,
            hour_of_day=int(row["hour_of_day"]),
            day_of_week=int(row["day_of_week"]),
            is_weekend=bool(row["is_weekend"]),
            device_changed=bool(row["device_changed"]),
            location_changed=bool(row["location_changed"]),
            sender_avg_amount_30d=float(row["sender_avg_amount_30d"]),
            amount_to_avg_ratio=float(row["amount_to_avg_ratio"]),
            txn_velocity_10m=int(row["txn_velocity_10m"]),
            txn_velocity_1h=int(row["txn_velocity_1h"]),
            is_new_recipient=bool(row["is_new_recipient"]),
            receiver_risk_flag=bool(row["receiver_risk_flag"]),
            geo_distance_km=float(random.randint(15, 850)) if row["location_changed"] else 0.0,
            raw_features_json=features_dict,
            computed_at=txn_time
        )
        db.add(feat)

        # 5c. Create RiskScore entity (separate record)
        score_obj = RiskScore(
            transaction_id=txn.id,
            model_version_id=model_ver.id,
            risk_score=risk_result["risk_score"],
            risk_tier=risk_result["risk_tier"],
            ml_probability=risk_result["ml_probability"],
            rule_score=sum(r["impact"] for r in risk_result["triggered_rules"]),
            recommendation=risk_result["recommendation"],
            triggered_rules=risk_result["triggered_rules"],
            top_factors=risk_result["top_factors"],
            evaluation_latency_ms=round(random.uniform(8.5, 22.0), 2),
            assessed_at=txn_time
        )
        db.add(score_obj)
        db.flush()

        # 5d. Create AnalystReview entity (separate record for elevated risk transactions)
        if risk_result["risk_tier"] in ["HIGH", "CRITICAL"]:
            analyst = random.choice(analysts)
            is_resolved = random.choice([True, False, False])
            decision = random.choice(["CONFIRMED_FRAUD", "FALSE_POSITIVE", "SUSPICIOUS_MONITOR"]) if is_resolved else None
            review_status = "RESOLVED" if is_resolved else random.choice(["OPEN", "INVESTIGATING"])
            resolved_time = txn_time + timedelta(minutes=random.randint(15, 120)) if is_resolved else None

            review = AnalystReview(
                transaction_id=txn.id,
                risk_score_id=score_obj.id,
                analyst_id=analyst.id if review_status != "OPEN" else None,
                severity=risk_result["risk_tier"],
                review_status=review_status,
                decision=decision,
                priority="CRITICAL" if risk_result["risk_tier"] == "CRITICAL" else "HIGH",
                analyst_notes=(
                    f"Auto-flagged with score {risk_result['risk_score']}. "
                    f"Triggers: {', '.join(r['rule_name'] for r in risk_result['triggered_rules'])}."
                ),
                action_taken="BLOCK_PAYEE_TOKEN" if decision == "CONFIRMED_FRAUD" else "NONE",
                reviewed_at=resolved_time,
                created_at=txn_time,
                updated_at=resolved_time or txn_time
            )
            db.add(review)
            seeded_reviews += 1

        # 5e. Create AuditEvent entity (immutable record of scoring event)
        audit_event = AuditEvent(
            event_type="TRANSACTION_SCORED",
            actor_type="SYSTEM",
            actor_id=user_map["system.scorer"].id,
            entity_type="TRANSACTION",
            entity_id=txn.id,
            ip_hash=ip_hash,
            event_data={
                "txn_reference": txn_ref,
                "amount": txn.amount,
                "risk_score": risk_result["risk_score"],
                "risk_tier": risk_result["risk_tier"],
                "recommendation": risk_result["recommendation"]
            },
            timestamp=txn_time
        )
        db.add(audit_event)
        seeded_audits += 1

        seeded_txns += 1

    db.commit()

    return {
        "status": "SUCCESS",
        "roles_seeded": len(role_map),
        "users_seeded": len(user_map),
        "model_version": model_ver.version_tag,
        "transactions_seeded": seeded_txns,
        "reviews_seeded": seeded_reviews,
        "audit_events_seeded": seeded_audits
    }


if __name__ == "__main__":
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        res = seed_database(db, force=True)
        print(f"Seed completed: {res}")
    finally:
        db.close()
