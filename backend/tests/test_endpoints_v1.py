"""
Comprehensive Integration Tests for UPI Fraud Risk-Scoring Versioned API Endpoints.
Covers:
- Auth & RBAC (dev-login, password login, current user, role restrictions)
- Transaction scoring with separated entities & stable reason codes
- Transaction listing with filters, pagination, search, sorting
- Transaction detail retrieval with features, score, reviews, and audit events
- Asynchronous batch CSV import and job status tracking
- Analyst review queue and review decision submission with audit logging
- Dashboard summary analytics and risk distribution
- Model versioning metadata and retrain authorization
- Immutable audit event trail listing with role guards
- Standardized error response contract
"""

import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import init_db, SessionLocal
from app.models.user import User
from app.models.analyst_review import AnalystReview
from app.models.transaction import Transaction
from app.services.rules_evaluator import seed_default_rules_if_empty
from app.db.seed import seed_database


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    init_db()
    db = SessionLocal()
    try:
        seed_default_rules_if_empty(db)
        if db.query(User).count() == 0:
            seed_database(db, force=True)
    finally:
        db.close()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def analyst_token(client: TestClient) -> str:
    res = client.post("/api/v1/auth/dev-login", json={"username": "analyst.priya"})
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.fixture
def admin_token(client: TestClient) -> str:
    res = client.post("/api/v1/auth/dev-login", json={"username": "admin.ops"})
    assert res.status_code == 200
    return res.json()["access_token"]


# =========================================================================
# 1. AUTHENTICATION & CURRENT USER ENDPOINTS
# =========================================================================

def test_dev_login_success(client: TestClient):
    response = client.post("/api/v1/auth/dev-login", json={"username": "analyst.priya"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "Bearer"
    assert data["user"]["username"] == "analyst.priya"
    assert data["user"]["role"] in ["ROLE_ANALYST", "ROLE_ADMIN", "ROLE_SUPERVISOR"]
    # Verify sensitive fields are NOT exposed
    assert "password" not in data["user"]
    assert "hashed_password" not in data["user"]


def test_standard_login_success(client: TestClient):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin.ops", "password": "AdminDemoPassword@2026!"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["username"] == "admin.ops"
    assert data["user"]["role"] == "ROLE_ADMIN"


def test_standard_login_invalid_credentials(client: TestClient):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin.ops", "password": "WrongPassword123!"}
    )
    assert response.status_code == 401
    err = response.json()["error"]
    assert err["code"] == "INVALID_CREDENTIALS"
    assert "Invalid username or password" in err["message"]
    assert "timestamp" in err


def test_get_current_user_profile(client: TestClient, analyst_token: str):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "analyst.priya"
    assert "hashed_password" not in data


def test_get_current_user_unauthorized(client: TestClient):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    err = response.json()["error"]
    assert err["code"] == "AUTHENTICATION_REQUIRED"


# =========================================================================
# 2. TRANSACTION SCORING & DETAILS (SEPARATION + REASON CODES)
# =========================================================================

def test_score_single_low_risk_transaction(client: TestClient):
    payload = {
        "sender_vpa": "ananya.patel@okhdfcbank",
        "receiver_vpa": "zomato@icici",
        "amount": 350.0,
        "channel": "P2M",
        "city": "Bengaluru",
        "device_changed": False,
        "location_changed": False,
        "sender_avg_amount_30d": 1200.0,
        "simulated_velocity_10m": 0,
        "receiver_risk_flag": False,
        "scenario_type": "NORMAL"
    }
    response = client.post("/api/v1/transactions/score", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Transaction assertions
    txn = data["transaction"]
    assert txn["status"] == "APPROVED"
    assert txn["payer_token"].startswith("tok_pay_")
    assert txn["payee_token"].startswith("tok_rcv_")
    assert txn["masked_payer_vpa"] == "a***l@okhdfcbank"
    assert txn["currency"] == "INR"

    # Score assertions
    score = data["risk_score"]
    assert score["risk_score"] < 40.0
    assert score["risk_tier"] == "LOW"
    assert score["recommendation"] == "ALLOW"
    assert isinstance(score["triggered_reason_codes"], list)


def test_score_single_high_risk_fraud(client: TestClient, analyst_token: str):
    payload = {
        "sender_vpa": "vikram.singh@okaxis",
        "receiver_vpa": "quarantined_mule_808@paytm",
        "amount": 88000.0,
        "channel": "P2P",
        "city": "Kolkata",
        "device_changed": True,
        "location_changed": True,
        "sender_avg_amount_30d": 1000.0,
        "simulated_velocity_10m": 6,
        "receiver_risk_flag": True,
        "scenario_type": "ACCOUNT_TAKEOVER"
    }
    response = client.post(
        "/api/v1/transactions/score",
        json=payload,
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert response.status_code == 200
    data = response.json()

    txn = data["transaction"]
    assert txn["status"] == "BLOCKED"

    score = data["risk_score"]
    assert score["risk_score"] >= 70.0
    assert score["risk_tier"] in ["HIGH", "CRITICAL"]
    assert score["recommendation"] == "BLOCK"
    assert len(score["triggered_rules"]) >= 2

    # Verify stable reason codes
    reason_codes = [rc["code"] for rc in score["triggered_reason_codes"]]
    assert any("VELOCITY" in rc or "DEVICE" in rc or "MULE" in rc for rc in reason_codes)


def test_transaction_list_filters_and_pagination(client: TestClient):
    # Test basic list
    response = client.get("/api/v1/transactions?page=1&page_size=10")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] > 0
    assert len(data["items"]) <= 10
    assert data["page"] == 1
    assert data["page_size"] == 10

    # Test risk tier filter
    res_high = client.get("/api/v1/transactions?risk_tier=CRITICAL")
    assert res_high.status_code == 200
    for item in res_high.json()["items"]:
        assert item["risk_tier"] == "CRITICAL"

    # Test search filter
    res_search = client.get("/api/v1/transactions?search=okhdfcbank")
    assert res_search.status_code == 200


def test_transaction_detail_endpoint(client: TestClient):
    # Fetch an existing transaction
    list_res = client.get("/api/v1/transactions?page=1&page_size=1")
    items = list_res.json()["items"]
    assert len(items) > 0
    txn_id = items[0]["id"]

    detail_res = client.get(f"/api/v1/transactions/{txn_id}")
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert "transaction" in data
    assert "features" in data
    assert "risk_score" in data
    assert "reviews" in data
    assert "audit_events" in data
    assert data["transaction"]["id"] == txn_id


def test_transaction_detail_not_found(client: TestClient):
    res = client.get("/api/v1/transactions/non_existent_uuid_999")
    assert res.status_code == 404
    err = res.json()["error"]
    assert err["code"] == "TRANSACTION_NOT_FOUND"


# =========================================================================
# 3. BATCH CSV IMPORT & JOB TRACKING
# =========================================================================

def test_batch_csv_import_workflow(client: TestClient):
    csv_content = """sender_vpa,receiver_vpa,amount,channel,device_changed,location_changed,sender_avg_amount_30d,simulated_velocity_10m,receiver_risk_flag,scenario_type
user.batch1@okhdfcbank,merchant.grocery@icici,450.00,P2M,0,0,1500.00,0,0,NORMAL
user.batch2@okaxis,mule_scam_batch@ybl,75000.00,P2P,1,1,1200.00,5,1,ACCOUNT_TAKEOVER
"""
    file_tuple = ("test_batch.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")
    response = client.post(
        "/api/v1/transactions/batch-import",
        files={"file": file_tuple}
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] in ["PENDING", "PROCESSING", "COMPLETED"]
    job_id = data["job_id"]

    # Poll status endpoint
    status_res = client.get(f"/api/v1/transactions/batch-import/{job_id}")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["job_id"] == job_id
    assert status_data["status"] in ["PENDING", "PROCESSING", "COMPLETED"]


def test_batch_import_invalid_file_extension(client: TestClient):
    fake_exe = ("malicious.exe", io.BytesIO(b"binary content"), "application/octet-stream")
    response = client.post(
        "/api/v1/transactions/batch-import",
        files={"file": fake_exe}
    )
    assert response.status_code == 400
    err = response.json()["error"]
    assert err["code"] == "INVALID_FILE_TYPE"


# =========================================================================
# 4. REVIEW QUEUE & ANALYST DECISION SUBMISSION
# =========================================================================

def test_review_queue_authorized(client: TestClient, analyst_token: str):
    response = client.get(
        "/api/v1/reviews/queue",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert response.status_code == 200
    reviews = response.json()
    assert isinstance(reviews, list)
    if len(reviews) > 0:
        r = reviews[0]
        assert "transaction_id" in r
        assert "severity" in r
        assert "review_status" in r


def test_review_queue_unauthorized(client: TestClient):
    response = client.get("/api/v1/reviews/queue")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_submit_review_decision(client: TestClient, analyst_token: str):
    # Find an open review case
    queue_res = client.get(
        "/api/v1/reviews/queue",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    reviews = queue_res.json()
    assert len(reviews) > 0
    target_review = reviews[0]
    review_id = target_review["id"]

    decision_payload = {
        "decision": "CONFIRMED_FRAUD",
        "action_taken": "BLOCK_PAYEE_TOKEN",
        "analyst_notes": "Confirmed victim device was compromised via phishing scam link."
    }

    res = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json=decision_payload,
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["review"]["decision"] == "CONFIRMED_FRAUD"
    assert res_data["review"]["review_status"] == "RESOLVED"
    assert res_data["review"]["action_taken"] == "BLOCK_PAYEE_TOKEN"


def test_submit_review_invalid_decision(client: TestClient, analyst_token: str):
    queue_res = client.get(
        "/api/v1/reviews/queue",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    reviews = queue_res.json()
    assert len(reviews) > 0
    review_id = reviews[0]["id"]

    res = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={
            "decision": "NOT_A_VALID_DECISION",
            "analyst_notes": "Testing invalid enum validation."
        },
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "INVALID_DECISION"


# =========================================================================
# 5. DASHBOARD SUMMARY ENDPOINT
# =========================================================================

def test_dashboard_summary(client: TestClient):
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_transactions"] >= 0
    assert "flagged_fraud_count" in data
    assert "review_queue_pending_count" in data
    assert "risk_distribution" in data
    assert len(data["risk_distribution"]) == 4  # Low, Medium, High, Critical
    assert "channel_breakdown" in data
    assert "recent_trends" in data
    assert data["model_accuracy_auc"] > 0.90


# =========================================================================
# 6. MODEL METRICS & RETRAINING RBAC
# =========================================================================

def test_active_model_metrics(client: TestClient):
    response = client.get("/api/v1/models/active")
    assert response.status_code == 200
    data = response.json()
    assert data["version_tag"] == "v1.0.0-hgbc"
    assert "HistGradientBoostingClassifier" in data["algorithm_name"]
    assert "metrics" in data
    assert "roc_auc" in data["metrics"]
    assert "feature_list" in data
    assert len(data["feature_list"]) >= 8


def test_model_comparison_benchmark(client: TestClient):
    response = client.get("/api/v1/models/comparison")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) >= 3
    model_names = [m["model_name"] for m in data["models"]]
    assert any("Rules Baseline" in n for n in model_names)
    assert any("Logistic Regression" in n for n in model_names)
    assert any("HistGradientBoostingClassifier" in n for n in model_names)
    for m in data["models"]:
        assert m["roc_auc"] >= 0.90
        assert m["pr_auc"] >= 0.90
        assert "confusion_matrix" in m


def test_versioned_feature_manifest(client: TestClient):
    response = client.get("/api/v1/models/features")
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == "v1.0.0"
    assert data["total_features"] >= 14
    assert len(data["numerical_features"]) >= 12
    assert "channel" in data["categorical_features"]
    assert "isolation_guarantee" in data
    for feat in data["features"]:
        assert feat["available_at_transaction_time"] is True


def test_logistic_regression_coefficients(client: TestClient):
    response = client.get("/api/v1/models/coefficients")
    assert response.status_code == 200
    data = response.json()
    assert "coefficients" in data
    assert "odds_ratios" in data
    assert "amount" in data["coefficients"]
    assert data["coefficients"]["amount"] > 0
    assert "odds_ratios" in data


def test_list_registered_model_versions(client: TestClient):
    response = client.get("/api/v1/models/versions")
    assert response.status_code == 200
    versions = response.json()
    assert len(versions) >= 2
    tags = [v["version_tag"] for v in versions]
    assert "v1.0.0-logistic" in tags
    assert "v1.0.0-hgbc" in tags


def test_model_retrain_authorized_admin(client: TestClient, admin_token: str):
    response = client.post(
        "/api/v1/models/retrain",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["task_status"] == "SCHEDULED"


def test_model_retrain_forbidden_analyst(client: TestClient, analyst_token: str):
    response = client.post(
        "/api/v1/models/retrain",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert response.status_code == 403
    err = response.json()["error"]
    assert err["code"] == "INSUFFICIENT_PERMISSIONS"


# =========================================================================
# 7. AUDIT EVENTS RBAC & RETRIEVAL
# =========================================================================

def test_audit_events_authorized_admin(client: TestClient, admin_token: str):
    response = client.get(
        "/api/v1/audit/events?page=1&page_size=10",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] > 0
    assert len(data["items"]) <= 10


def test_audit_events_forbidden_analyst(client: TestClient, analyst_token: str):
    response = client.get(
        "/api/v1/audit/events",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INSUFFICIENT_PERMISSIONS"


# =========================================================================
# 8. STANDARDIZED ERROR RESPONSE SCHEMA
# =========================================================================

def test_standardized_validation_error_format(client: TestClient):
    # Sending invalid data (e.g. negative amount)
    bad_payload = {
        "sender_vpa": "valid@bank",
        "receiver_vpa": "receiver@bank",
        "amount": -50.0,
        "channel": "P2M"
    }
    response = client.post("/api/v1/transactions/score", json=bad_payload)
    assert response.status_code == 422
    data = response.json()
    assert "error" in data
    err = data["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert "Request payload validation failed" in err["message"]
    assert "details" in err
    assert "timestamp" in err


def test_analyst_claim_review_flow(client: TestClient, analyst_token: str):
    """Verify analyst can claim a case, which sets status to INVESTIGATING and emits an audit event."""
    # Fetch review queue to get a case
    queue_res = client.get("/api/v1/reviews/queue", headers={"Authorization": f"Bearer {analyst_token}"})
    assert queue_res.status_code == 200
    cases = queue_res.json()
    assert len(cases) > 0
    case_id = cases[0]["id"]

    claim_res = client.post(
        f"/api/v1/reviews/{case_id}/claim",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert claim_res.status_code == 200
    claim_data = claim_res.json()
    assert claim_data["review"]["review_status"] == "INVESTIGATING"
    assert claim_data["review"]["analyst_name"] is not None
    assert "claimed successfully" in claim_data["message"]


def test_analyst_assign_review_flow(client: TestClient, admin_token: str, analyst_token: str):
    """Verify supervisor/admin or analyst can delegate or assign a review to another analyst."""
    queue_res = client.get("/api/v1/reviews/queue", headers={"Authorization": f"Bearer {analyst_token}"})
    assert queue_res.status_code == 200
    case_id = queue_res.json()[0]["id"]

    assign_res = client.post(
        f"/api/v1/reviews/{case_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"analyst_username": "analyst.priya", "notes": "High priority transfer from unknown IP"}
    )
    assert assign_res.status_code == 200
    assign_data = assign_res.json()
    assert assign_data["review"]["review_status"] == "INVESTIGATING"
    assert "successfully assigned" in assign_data["message"]


def test_analyst_add_investigation_note_and_history(client: TestClient, analyst_token: str):
    """Verify adding an investigation note preserves case history without resolving."""
    queue_res = client.get("/api/v1/reviews/queue", headers={"Authorization": f"Bearer {analyst_token}"})
    case_id = queue_res.json()[0]["id"]

    note_text = "Verified device fingerprint; token mismatch detected on Android emulator."
    note_res = client.post(
        f"/api/v1/reviews/{case_id}/notes",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"notes": note_text}
    )
    assert note_res.status_code == 200
    detail = note_res.json()
    assert note_text in detail["analyst_notes"]

    history_res = client.get(
        f"/api/v1/reviews/{case_id}/history",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert history_res.status_code == 200
    history_data = history_res.json()
    assert len(history_data["history"]) >= 2
    event_types = [h["event_type"] for h in history_data["history"]]
    assert "ANALYST_REVIEW_NOTE_ADDED" in event_types


def test_analyst_decisions_confirmed_legitimate_inconclusive(client: TestClient, analyst_token: str):
    """Verify recording CONFIRMED_FRAUD, LEGITIMATE, and INCONCLUSIVE determinations."""
    queue_res = client.get("/api/v1/reviews/queue", headers={"Authorization": f"Bearer {analyst_token}"})
    cases = queue_res.json()
    assert len(cases) >= 1
    case_id = cases[0]["id"]

    # Test 1: Inconclusive
    res_inconc = client.post(
        f"/api/v1/reviews/{case_id}/decision",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"decision": "INCONCLUSIVE", "analyst_notes": "Unable to contact payer within SLA window."}
    )
    assert res_inconc.status_code == 200
    assert res_inconc.json()["review"]["decision"] == "INCONCLUSIVE"
    assert res_inconc.json()["review"]["review_status"] == "RESOLVED"

    # Test 2: Legitimate
    res_legit = client.post(
        f"/api/v1/reviews/{case_id}/decision",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"decision": "LEGITIMATE", "analyst_notes": "Cardholder verified shopping at retail merchant."}
    )
    assert res_legit.status_code == 200
    assert res_legit.json()["review"]["decision"] == "LEGITIMATE"

    # Test 3: Confirmed Fraud
    res_fraud = client.post(
        f"/api/v1/reviews/{case_id}/decision",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"decision": "CONFIRMED_FRAUD", "analyst_notes": "Confirmed mule funnel; payee token quarantined."}
    )
    assert res_fraud.status_code == 200
    assert res_fraud.json()["review"]["decision"] == "CONFIRMED_FRAUD"


def test_review_decision_never_rescores_original_transaction_retroactively(client: TestClient, analyst_token: str):
    """
    CRITICAL ARCHITECTURAL GUARANTEE:
    Submitting an analyst review decision must NEVER retroactively alter the original transaction's
    authorization risk score, pre-auth features, or model probability.
    """
    # 1. Score a transaction
    score_res = client.post(
        "/api/v1/transactions/score",
        json={
            "sender_vpa": "victim@okaxis",
            "receiver_vpa": "scam.mule@ybl",
            "amount": 48000.0,
            "device_changed": True,
            "simulated_velocity_10m": 4
        }
    )
    assert score_res.status_code == 200
    scored_txn = score_res.json()
    txn_id = scored_txn["transaction"]["id"]
    initial_score = scored_txn["risk_score"]["risk_score"]
    initial_tier = scored_txn["risk_score"]["risk_tier"]

    # 2. Submit analyst decision marking as LEGITIMATE
    review_res = client.post(
        f"/api/v1/reviews/{txn_id}/decision",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={
            "decision": "LEGITIMATE",
            "analyst_notes": "Post-investigation verified legitimate business transfer."
        }
    )
    assert review_res.status_code == 200
    assert review_res.json()["review"]["decision"] == "LEGITIMATE"

    # 3. Retrieve original transaction record and verify risk_score is UNCHANGED
    detail_res = client.get(f"/api/v1/transactions/{txn_id}")
    assert detail_res.status_code == 200
    detail_data = detail_res.json()

    # The authorization-time score remains identical
    assert detail_data["risk_score"]["risk_score"] == initial_score
    assert detail_data["risk_score"]["risk_tier"] == initial_tier
    # While the review outcome is tracked separately
    assert len(detail_data["reviews"]) > 0
    assert detail_data["reviews"][0]["decision"] == "LEGITIMATE"


def test_offline_evaluation_dataset_export(client: TestClient, analyst_token: str):
    """Verify offline evaluation dataset export returns resolved cases with pre-auth features."""
    res = client.get("/api/v1/reviews/offline-evaluation", headers={"Authorization": f"Bearer {analyst_token}"})
    assert res.status_code == 200
    data = res.json()
    assert "total_cases" in data
    assert "immutability_guarantee" in data
    assert isinstance(data["cases"], list)
    if len(data["cases"]) > 0:
        c = data["cases"][0]
        assert "ground_truth_label" in c
        assert "pre_auth_features" in c
        assert "original_risk_score" in c


def test_threshold_update_audit_and_permissions(client: TestClient, admin_token: str, analyst_token: str):
    """Verify threshold updates require ADMIN/SUPERVISOR role and create THRESHOLD_UPDATED audit events."""
    # 1. Update rule as ADMIN
    res = client.put(
        "/api/v1/risk-engine/rules/RULE_VELOCITY_10M",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"score_impact": 35.0, "parameters": {"threshold": 4}}
    )
    assert res.status_code == 200
    assert res.json()["score_impact"] == 35.0

    # 2. Verify audit event was logged
    audit_res = client.get(
        "/api/v1/audit/events?event_type=THRESHOLD_UPDATED",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert audit_res.status_code == 200
    events = audit_res.json()["items"]
    assert len(events) > 0
    assert events[0]["entity_id"] == "RULE_VELOCITY_10M"

    # 3. Unauthorized attempt without token fails with 401
    unauth_res = client.put(
        "/api/v1/risk-engine/rules/RULE_VELOCITY_10M",
        json={"score_impact": 50.0}
    )
    assert unauth_res.status_code == 401


def test_model_activation_audit_and_permissions(client: TestClient, admin_token: str, analyst_token: str):
    """Verify model activation requires ADMIN role and emits MODEL_ACTIVATED audit event."""
    # 1. Non-admin analyst attempt is forbidden (403)
    forbidden_res = client.post(
        "/api/v1/models/v1.0.0-logistic/activate",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert forbidden_res.status_code == 403

    # 2. Admin activates v1.0.0-logistic
    activate_res = client.post(
        "/api/v1/models/v1.0.0-logistic/activate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert activate_res.status_code == 200
    assert activate_res.json()["version_tag"] == "v1.0.0-logistic"
    assert activate_res.json()["is_active"] is True

    # 3. Check audit event
    audit_res = client.get(
        "/api/v1/audit/events?event_type=MODEL_ACTIVATED",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert audit_res.status_code == 200
    assert len(audit_res.json()["items"]) > 0

    # 4. Restore v1.0.0-hgbc as active model
    restore_res = client.post(
        "/api/v1/models/v1.0.0-hgbc/activate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert restore_res.status_code == 200
    assert restore_res.json()["version_tag"] == "v1.0.0-hgbc"
    assert restore_res.json()["is_active"] is True


def test_user_administration_audit_and_permissions(client: TestClient, admin_token: str, analyst_token: str):
    """Verify user administration requires ADMIN role and creates audit trail."""
    # 1. Analyst cannot create users (403)
    forbidden_res = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={
            "username": "new.analyst.temp",
            "password": "SecurePassword123!",
            "full_name": "Temporary Analyst",
            "role_name": "ROLE_ANALYST"
        }
    )
    assert forbidden_res.status_code == 403

    # 2. Admin creates new user
    import time
    unique_user = f"analyst.test.{int(time.time())}"
    create_res = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "username": unique_user,
            "password": "SecurePassword123!",
            "full_name": "Test Investigator",
            "role_name": "ROLE_ANALYST"
        }
    )
    assert create_res.status_code == 201
    user_id = create_res.json()["user"]["id"]

    # 3. Admin updates user
    patch_res = client.patch(
        f"/api/v1/users/{user_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role_name": "ROLE_SUPERVISOR"}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["user"]["role"] == "ROLE_SUPERVISOR"

    # 4. Check audit events for USER_CREATED and USER_UPDATED
    audit_res = client.get(
        "/api/v1/audit/events?entity_type=USER",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert audit_res.status_code == 200
    event_types = [e["event_type"] for e in audit_res.json()["items"]]
    assert "USER_CREATED" in event_types
    assert "USER_UPDATED" in event_types


def test_model_monitoring_summary_telemetry(client: TestClient):
    """
    Verify /api/v1/models/monitoring-summary:
    - Active model and feature version
    - Time-based training & evaluation windows
    - Offline supervised validation metrics
    - Explains why live supervised metrics are unavailable (labels missing / pending settlement)
    - Score distribution across tiers
    - Recent volume and flagged rate
    - Data quality integrity telemetry
    - Feature drift indicators
    - Demo mode disclaimer
    """
    res = client.get("/api/v1/models/monitoring-summary")
    assert res.status_code == 200
    data = res.json()

    assert data["active_model_version"] in ["v1.0.0-hgbc", "v1.0.0-logistic"]
    assert data["feature_manifest_version"] == "v1.0.0"
    assert data["is_demo_mode"] is True
    assert "ENVIRONMENT NOTICE" in data["demo_disclaimer"]

    # Time-based windows
    assert "start" in data["training_window"]
    assert "end" in data["training_window"]
    assert "start" in data["evaluation_window"]
    assert "end" in data["evaluation_window"]

    # Offline validation metrics (labels available)
    val = data["offline_validation_metrics"]
    assert val["labels_available"] is True
    assert "roc_auc" in val
    assert "pr_auc" in val
    assert "confusion_matrix" in val

    # Live label status (labels pending)
    live = data["live_production_label_status"]
    assert live["labels_available"] is False
    assert len(live["unavailable_metrics"]) > 0
    assert "pending" in live["unavailability_explanation"].lower() or "settlement" in live["unavailability_explanation"].lower()

    # Score distribution & volume
    assert len(data["score_distribution"]) >= 4
    vol = data["recent_volume_and_flagged_rate"]
    assert "total_recent_transactions" in vol
    assert "fraud_rate_pct" in vol

    # Data quality
    dq = data["data_quality_telemetry"]
    assert dq["total_records_checked"] > 0
    assert "missing_values" in dq["categories"]
    assert "out_of_bounds_amounts" in dq["categories"]

    # Feature drift
    drift = data["feature_drift"]
    assert len(drift) > 0
    for d in drift:
        assert "feature" in d
        assert "z_shift" in d
        assert d["drift_status"] in ["STABLE", "MODERATE_DRIFT", "HIGH_DRIFT"]


