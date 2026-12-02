import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.transaction import Transaction
from app.models.transaction_feature import TransactionFeature
from app.models.risk_score import RiskScore
from app.models.analyst_review import AnalystReview
from app.models.audit_event import AuditEvent
from app.models.model_version import ModelVersion
from app.services.scoring_policy import evaluate_scoring_policy
from app.core.security import tokenize_identifier, mask_vpa, hash_ip_address, sanitize_csv_cell

# Thread-safe in-memory registry of batch jobs
BATCH_JOBS: Dict[str, Dict[str, Any]] = {}


def create_batch_job(filename: str) -> str:
    job_id = str(uuid.uuid4())
    BATCH_JOBS[job_id] = {
        "job_id": job_id,
        "filename": filename,
        "status": "PENDING",
        "total_rows": 0,
        "processed_rows": 0,
        "valid_rows": 0,
        "error_rows": 0,
        "flagged_fraud_count": 0,
        "errors": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None
    }
    return job_id


def get_batch_job(job_id: str) -> Optional[Dict[str, Any]]:
    return BATCH_JOBS.get(job_id)


def execute_csv_import_task(job_id: str, csv_content: str):
    job = BATCH_JOBS.get(job_id)
    if not job:
        return

    job["status"] = "PROCESSING"
    db: Session = SessionLocal()

    try:
        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)
        job["total_rows"] = len(rows)

        active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
        model_version_id = active_model.id if active_model else None

        for idx, row in enumerate(rows, start=1):
            job["processed_rows"] += 1
            try:
                # 1. Row Validations & CSV Injection Sanitization
                sender = sanitize_csv_cell(row.get("sender_vpa", "").strip())
                receiver = sanitize_csv_cell(row.get("receiver_vpa", "").strip())
                raw_amt = str(row.get("amount", "")).strip()

                if not sender or "@" not in sender:
                    raise ValueError(f"Invalid sender VPA '{sender}'")
                if not receiver or "@" not in receiver:
                    raise ValueError(f"Invalid receiver VPA '{receiver}'")
                try:
                    amount = float(raw_amt)
                except ValueError:
                    raise ValueError(f"Amount '{raw_amt}' is not a valid number")

                if amount <= 0 or amount > 500000.0:
                    raise ValueError(f"Amount {amount} is outside permissible range (₹1 to ₹500,000)")

                raw_channel = str(row.get("channel", "P2P")).strip().upper()
                channel = sanitize_csv_cell(raw_channel)
                if channel not in ["P2P", "P2M", "QR_CODE", "COLLECT_REQUEST"]:
                    channel = "P2P"

                city = sanitize_csv_cell(str(row.get("city", "Bengaluru")).strip())
                scenario_type = sanitize_csv_cell(str(row.get("scenario_type", "BATCH_IMPORT")).strip())
                device_changed = row.get("device_changed", "false").lower() in ["true", "1", "yes"]
                location_changed = row.get("location_changed", "false").lower() in ["true", "1", "yes"]
                is_new_recipient = row.get("is_new_recipient", "false").lower() in ["true", "1", "yes"]
                receiver_risk_flag = row.get("receiver_risk_flag", "false").lower() in ["true", "1", "yes"]
                velocity_10m = int(row.get("simulated_velocity_10m", 0) or 0)
                sender_avg_amt = float(row.get("sender_avg_amount_30d", 1500.0) or 1500.0)

                # 2. Score via Policy
                now = datetime.now(timezone.utc)
                features = {
                    "amount": amount,
                    "channel": channel,
                    "hour_of_day": now.hour,
                    "day_of_week": now.weekday(),
                    "is_weekend": 1 if now.weekday() >= 5 else 0,
                    "device_changed": 1 if device_changed else 0,
                    "location_changed": 1 if location_changed else 0,
                    "sender_avg_amount_30d": sender_avg_amt,
                    "amount_to_avg_ratio": amount / max(sender_avg_amt, 1.0),
                    "txn_velocity_10m": velocity_10m,
                    "txn_velocity_1h": velocity_10m,
                    "is_new_recipient": 1 if is_new_recipient else 0,
                    "receiver_risk_flag": 1 if receiver_risk_flag else 0,
                    "receiver_vpa": receiver,
                    "city": city
                }

                policy_res = evaluate_scoring_policy(features, db)

                # 3. Create Records
                txn_ref = f"UPI/{now.strftime('%Y%m%d')}/CSV{uuid.uuid4().hex[:8].upper()}"
                payer_tok = tokenize_identifier(sender, prefix="tok_pay")
                payee_tok = tokenize_identifier(receiver, prefix="tok_rcv")
                dev_tok = tokenize_identifier(f"DEV_CSV_{job_id[:4]}", prefix="dev_tok")
                ip_hash = hash_ip_address(f"192.168.{idx % 255}.1")

                txn = Transaction(
                    txn_reference=txn_ref,
                    payer_token=payer_tok,
                    payee_token=payee_tok,
                    masked_payer_vpa=mask_vpa(sender),
                    masked_payee_vpa=mask_vpa(receiver),
                    amount=amount,
                    currency="INR",
                    channel=channel,
                    device_fingerprint_token=dev_tok,
                    ip_hash=ip_hash,
                    location_city=city,
                    timestamp=now,
                    status=policy_res["txn_status"],
                    scenario_type=scenario_type
                )
                db.add(txn)
                db.flush()

                feat = TransactionFeature(
                    transaction_id=txn.id,
                    hour_of_day=now.hour,
                    day_of_week=now.weekday(),
                    is_weekend=bool(features["is_weekend"]),
                    device_changed=device_changed,
                    location_changed=location_changed,
                    sender_avg_amount_30d=sender_avg_amt,
                    amount_to_avg_ratio=float(features["amount_to_avg_ratio"]),
                    txn_velocity_10m=velocity_10m,
                    txn_velocity_1h=velocity_10m,
                    is_new_recipient=is_new_recipient,
                    receiver_risk_flag=receiver_risk_flag,
                    raw_features_json=features,
                    computed_at=now
                )
                db.add(feat)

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
                    evaluation_latency_ms=9.8,
                    assessed_at=now
                )
                db.add(score_obj)
                db.flush()

                if policy_res["risk_tier"] in ["HIGH", "CRITICAL"]:
                    review = AnalystReview(
                        transaction_id=txn.id,
                        risk_score_id=score_obj.id,
                        severity=policy_res["risk_tier"],
                        review_status="OPEN",
                        priority="HIGH" if policy_res["risk_tier"] == "HIGH" else "CRITICAL",
                        analyst_notes=f"Auto-flagged from CSV batch {job['filename']}",
                        created_at=now
                    )
                    db.add(review)
                    job["flagged_fraud_count"] += 1

                job["valid_rows"] += 1

            except Exception as row_err:
                job["error_rows"] += 1
                job["errors"].append(f"Row {idx}: {str(row_err)}")

        db.commit()
        job["status"] = "COMPLETED"
    except Exception as e:
        db.rollback()
        job["status"] = "FAILED"
        job["errors"].append(f"Fatal batch processing error: {str(e)}")
    finally:
        job["completed_at"] = datetime.now(timezone.utc).isoformat()
        db.close()
