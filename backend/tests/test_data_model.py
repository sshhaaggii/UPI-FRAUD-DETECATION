"""
Tests for Data Model, Entity Separation, Pseudonymization, and Validations.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.db.session import get_db, SessionLocal, init_db
from app.models.role import Role
from app.models.user import User
from app.models.transaction import Transaction
from app.models.transaction_feature import TransactionFeature
from app.models.risk_score import RiskScore
from app.models.analyst_review import AnalystReview
from app.models.model_version import ModelVersion
from app.models.audit_event import AuditEvent
from app.core.security import verify_password


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    init_db()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_seed_roles_and_users(db: Session):
    roles = db.query(Role).all()
    role_names = [r.name for r in roles]
    assert "ROLE_ADMIN" in role_names
    assert "ROLE_ANALYST" in role_names
    assert "ROLE_SUPERVISOR" in role_names
    assert "ROLE_SYSTEM" in role_names

    users = db.query(User).all()
    assert len(users) >= 4
    admin = db.query(User).filter(User.username == "admin.ops").first()
    assert admin is not None
    assert admin.hashed_password.startswith("pbkdf2_sha256$")
    assert verify_password("AdminDemoPassword@2026!", admin.hashed_password) is True
    # Ensure plain text password is NEVER stored
    assert admin.hashed_password != "AdminDemoPassword@2026!"


def test_model_version_record(db: Session):
    model_ver = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    assert model_ver is not None
    assert model_ver.version_tag == "v1.0.0-hgbc"
    assert "HistGradientBoostingClassifier" in model_ver.algorithm_name
    assert "roc_auc" in model_ver.metrics


def test_entity_separation_and_tokenization(client: TestClient, db: Session):
    payload = {
        "sender_vpa": "priya.sharma@okhdfcbank",
        "receiver_vpa": "suspicious_mule_404@ybl",
        "amount": 75000.0,
        "channel": "P2P",
        "device_id": "DEVICE_HARDWARE_XYZ_99",
        "ip_address": "49.207.180.25",
        "city": "Mumbai",
        "device_changed": True,
        "location_changed": True,
        "sender_avg_amount_30d": 1200.0,
        "simulated_velocity_10m": 5,
        "receiver_risk_flag": True,
        "scenario_type": "ACCOUNT_TAKEOVER"
    }
    response = client.post("/api/v1/transactions/simulate", json=payload)
    assert response.status_code == 200
    res_data = response.json()
    txn_id = res_data["transaction"]["id"]

    # 1. Verify Transaction Entity
    txn = db.query(Transaction).filter(Transaction.id == txn_id).first()
    assert txn is not None
    assert txn.payer_token.startswith("tok_pay_")
    assert txn.payee_token.startswith("tok_rcv_")
    assert txn.masked_payer_vpa == "p***a@okhdfcbank"
    assert txn.masked_payee_vpa == "s***4@ybl"
    assert txn.device_fingerprint_token.startswith("dev_tok_")
    assert txn.ip_hash.startswith("ip_hash_")
    assert txn.txn_reference.startswith("UPI/")

    # 2. Verify TransactionFeature Entity (Separated Record)
    feat = db.query(TransactionFeature).filter(TransactionFeature.transaction_id == txn_id).first()
    assert feat is not None
    assert feat.device_changed is True
    assert feat.location_changed is True
    assert feat.txn_velocity_10m == 5
    assert feat.receiver_risk_flag is True

    # 3. Verify RiskScore Entity (Separated Record)
    score = db.query(RiskScore).filter(RiskScore.transaction_id == txn_id).first()
    assert score is not None
    assert score.risk_score >= 70.0
    assert score.risk_tier in ["HIGH", "CRITICAL"]
    assert score.model_version_id is not None
    assert len(score.triggered_rules) > 0

    # 4. Verify AnalystReview Entity (Separated Record for High/Critical Risk)
    review = db.query(AnalystReview).filter(AnalystReview.transaction_id == txn_id).first()
    assert review is not None
    assert review.severity in ["HIGH", "CRITICAL"]
    assert review.review_status == "OPEN"

    # 5. Verify AuditEvent Entity (Separated Record)
    audit = db.query(AuditEvent).filter(
        AuditEvent.entity_id == txn_id,
        AuditEvent.event_type == "TRANSACTION_SCORED"
    ).first()
    assert audit is not None
    assert audit.actor_type == "SYSTEM"


def test_amount_range_validation(client: TestClient):
    # Amount <= 0 should be rejected
    payload_zero = {
        "sender_vpa": "user@okhdfcbank",
        "receiver_vpa": "merchant@icici",
        "amount": 0.0,
        "channel": "P2M"
    }
    res1 = client.post("/api/v1/transactions/simulate", json=payload_zero)
    assert res1.status_code == 422

    # Amount > 500,000 should be rejected
    payload_excess = {
        "sender_vpa": "user@okhdfcbank",
        "receiver_vpa": "merchant@icici",
        "amount": 600000.0,
        "channel": "P2M"
    }
    res2 = client.post("/api/v1/transactions/simulate", json=payload_excess)
    assert res2.status_code == 422


def test_vpa_format_validation(client: TestClient):
    payload_invalid_vpa = {
        "sender_vpa": "invalid_vpa_without_bank",
        "receiver_vpa": "merchant@icici",
        "amount": 100.0,
        "channel": "P2M"
    }
    res = client.post("/api/v1/transactions/simulate", json=payload_invalid_vpa)
    assert res.status_code == 422


def test_forbid_sensitive_credentials(client: TestClient):
    # Attempting to supply plain text PIN/OTP/Password should be rejected by schema validator
    payload_with_pin = {
        "sender_vpa": "user@okhdfcbank",
        "receiver_vpa": "merchant@icici",
        "amount": 100.0,
        "channel": "P2M",
        "upi_pin": "123456"  # Forbidden extra field!
    }
    res = client.post("/api/v1/transactions/simulate", json=payload_with_pin)
    assert res.status_code == 422
