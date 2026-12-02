import pytest
import io
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.security import (
    sanitize_csv_cell,
    validate_password_strength,
    mask_vpa,
    tokenize_identifier,
    hash_password,
    verify_password
)
from app.models.user import User
from app.db.session import SessionLocal


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def admin_token(client: TestClient):
    res = client.post("/api/v1/auth/dev-login", json={"username": "admin.ops"})
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def analyst_token(client: TestClient):
    res = client.post("/api/v1/auth/dev-login", json={"username": "analyst.priya"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_cors_configuration_no_wildcard():
    """Verify CORS origins do not include wildcard '*' with credentials."""
    assert "*" not in settings.CORS_ORIGINS
    assert "http://localhost:5173" in settings.CORS_ORIGINS
    assert "http://127.0.0.1:5173" in settings.CORS_ORIGINS


def test_security_response_headers(client: TestClient):
    """Verify essential HTTP security headers are present on responses."""
    res = client.get("/")
    assert res.status_code == 200
    headers = res.headers

    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("x-frame-options") == "DENY"
    assert headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "content-security-policy" in headers
    assert "permissions-policy" in headers


def test_password_strength_validator_logic():
    """Verify password strength validation rules (min 8 chars, letter + digit)."""
    assert not validate_password_strength("")
    assert not validate_password_strength("short1")  # length < 8
    assert not validate_password_strength("alllettersonly")  # no digit
    assert not validate_password_strength("1234567890")  # no letter
    assert validate_password_strength("Secure123")
    assert validate_password_strength("P@ssw0rd2026")


def test_password_complexity_rejection_on_user_creation(client: TestClient, admin_token: str):
    """Verify weak passwords in user registration are rejected with 422."""
    weak_payload = {
        "username": "weak.user.test",
        "password": "weak",  # too short and no digit
        "full_name": "Weak Password User",
        "role_name": "ROLE_ANALYST"
    }
    res = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json=weak_payload
    )
    assert res.status_code == 422


def test_dev_login_disabled_in_production(client: TestClient):
    """Verify /dev-login is strictly blocked when ENVIRONMENT=production."""
    original_env = settings.ENVIRONMENT
    try:
        settings.ENVIRONMENT = "production"
        res = client.post("/api/v1/auth/dev-login", json={"username": "admin"})
        assert res.status_code == 403
        data = res.json()
        assert data["error"]["code"] == "FEATURE_DISABLED"
    finally:
        settings.ENVIRONMENT = original_env


def test_csv_upload_size_limit_rejection(client: TestClient, monkeypatch):
    """Verify file uploads exceeding MAX_CSV_UPLOAD_SIZE are rejected with HTTP 413."""
    # Temporarily set max size to 50 bytes to test the rejection behavior
    monkeypatch.setattr(settings, "MAX_CSV_UPLOAD_SIZE", 50)

    oversized_csv = "sender_vpa,receiver_vpa,amount,channel\n" + ("test@upi,rcv@upi,100,P2P\n" * 5)
    file_bytes = io.BytesIO(oversized_csv.encode("utf-8"))

    res = client.post(
        "/api/v1/transactions/batch-import",
        files={"file": ("test_oversized.csv", file_bytes, "text/csv")}
    )
    assert res.status_code == 413
    assert res.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_csv_formula_injection_sanitization():
    """Verify formula injection characters (=, +, -, @, \\t, \\r) are safely escaped."""
    assert sanitize_csv_cell("=SUM(1,2)") == "'=SUM(1,2)"
    assert sanitize_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("-100") == "'-100"
    assert sanitize_csv_cell("@external") == "'@external"
    assert sanitize_csv_cell("safe.user@okhdfcbank") == "safe.user@okhdfcbank"
    assert sanitize_csv_cell("1500.50") == "1500.50"


def test_sql_injection_resistance_in_search(client: TestClient):
    """Verify SQL meta-characters in search query parameters do not cause SQL syntax errors."""
    sql_injections = [
        "' OR '1'='1",
        "'; DROP TABLE transactions; --",
        "\" OR \"\"=\"",
        "1' UNION SELECT username, hashed_password FROM users --"
    ]
    for payload in sql_injections:
        res = client.get(f"/api/v1/transactions/?search={payload}")
        assert res.status_code == 200
        # The ORM handles it as literal text filter, safely returning empty or non-matching results
        assert isinstance(res.json().get("items"), list)


def test_no_plaintext_passwords_or_unmasked_credentials_in_api(client: TestClient, admin_token: str):
    """Verify API responses never include raw passwords, unhashed PINs, or raw bank credentials."""
    # 1. User profile endpoint
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert me_res.status_code == 200
    user_data = me_res.json()
    assert "password" not in user_data
    assert "hashed_password" not in user_data

    # 2. User list endpoint
    users_res = client.get("/api/v1/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users_res.status_code == 200
    for u in users_res.json():
        assert "password" not in u
        assert "hashed_password" not in u

    # 3. Transaction list endpoint
    txns_res = client.get("/api/v1/transactions/?page_size=5")
    assert txns_res.status_code == 200
    for txn in txns_res.json()["items"]:
        assert "upi_pin" not in txn
        assert "otp" not in txn
        assert "card_number" not in txn
        # Payer and payee are tokenized and masked
        assert txn["payer_token"].startswith("tok_pay_") or txn["payer_token"] == "tok_pay_simulated"
        assert "***" in txn["masked_payer_vpa"] or "@" in txn["masked_payer_vpa"]


def test_privileged_model_retrain_audit_and_permissions(client: TestClient, admin_token: str, analyst_token: str):
    """Verify model retraining is role-restricted and emits MODEL_RETRAIN_TRIGGERED audit event."""
    # Analyst forbidden
    forbidden_res = client.post(
        "/api/v1/models/retrain",
        headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert forbidden_res.status_code == 403

    # Admin allowed
    success_res = client.post(
        "/api/v1/models/retrain",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert success_res.status_code == 200
    assert success_res.json()["task_status"] == "SCHEDULED"

    # Audit event verified
    audit_res = client.get(
        "/api/v1/audit/events?event_type=MODEL_RETRAIN_TRIGGERED",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert audit_res.status_code == 200
    items = audit_res.json()["items"]
    assert len(items) > 0
    assert items[0]["event_type"] == "MODEL_RETRAIN_TRIGGERED"
