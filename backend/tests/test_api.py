"""
Unit and integration tests for UPI Fraud Detection API & Risk Engine.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import init_db


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    init_db()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ONLINE"
    assert "/api/v1" in data["api_v1"]


def test_simulate_low_risk_transaction(client):
    payload = {
        "sender_vpa": "rahul.sharma@okhdfcbank",
        "receiver_vpa": "swiggy@icici",
        "amount": 450.0,
        "channel": "P2M",
        "device_changed": False,
        "location_changed": False,
        "sender_avg_amount_30d": 1500.0,
        "simulated_velocity_10m": 0,
        "receiver_risk_flag": False,
        "scenario_type": "NORMAL"
    }
    response = client.post("/api/v1/transactions/simulate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["transaction"]["status"] == "APPROVED"
    assert data["risk_assessment"]["risk_tier"] == "LOW"
    assert data["risk_assessment"]["recommendation"] == "ALLOW"


def test_simulate_high_risk_fraud(client):
    payload = {
        "sender_vpa": "priya.verma@okaxis",
        "receiver_vpa": "suspicious_mule_992@upi",
        "amount": 95000.0,
        "channel": "P2P",
        "device_changed": True,
        "location_changed": True,
        "sender_avg_amount_30d": 1200.0,
        "simulated_velocity_10m": 5,
        "receiver_risk_flag": True,
        "scenario_type": "ACCOUNT_TAKEOVER"
    }
    response = client.post("/api/v1/transactions/simulate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["transaction"]["status"] == "BLOCKED"
    assert data["risk_assessment"]["risk_tier"] in ["HIGH", "CRITICAL"]
    assert data["risk_assessment"]["recommendation"] == "BLOCK"
    assert len(data["risk_assessment"]["triggered_rules"]) > 0


def test_analytics_overview(client):
    response = client.get("/api/v1/analytics/overview")
    assert response.status_code == 200
    data = response.json()
    assert "total_transactions" in data
    assert data["total_transactions"] > 0
    assert "fraud_rate_pct" in data


def test_get_rules(client):
    response = client.get("/api/v1/risk-engine/rules")
    assert response.status_code == 200
    rules = response.json()
    assert len(rules) >= 5
    codes = [r["rule_code"] for r in rules]
    assert "RULE_VELOCITY_10M" in codes
