# UPI Fraud Detection & Transaction Risk Scoring Platform

An intelligent real-time transaction monitoring, heuristic rule evaluation, and fraud risk scoring platform simulating Indian Unified Payments Interface (UPI) flows. Combines deterministic business policies with scikit-learn machine learning, explainability factors, privacy-preserving tokenization, and human-in-the-loop analyst triage workflows.

> [!IMPORTANT]
> **Academic & Demonstration Scope**:
> - **100% synthetic, pseudonymized data** mimicking realistic Indian UPI payment patterns.
> - **Zero live banking integrations, zero real money transfers, and zero real customer PII**.
> - **Never stores UPI PINs, OTPs, passwords in plain text, or payment credentials**.

---

## Architecture Overview

```
UPI FRAD/
├── backend/
│   ├── alembic/              # Database migration scripts (Alembic)
│   ├── alembic.ini           # Alembic configuration
│   ├── app/
│   │   ├── api/v1/           # Versioned REST APIs (auth, transactions, reviews, models, audit, rules)
│   │   ├── core/             # Configuration, PBKDF2 hashing, salted tokenization, CORS, security headers
│   │   ├── db/               # SQLAlchemy engine, session, Base, and synthetic seed generator
│   │   ├── models/           # Normalized relational entities (Transaction, Feature, RiskScore, Review, Audit)
│   │   ├── schemas/          # Pydantic v2 validation models
│   │   └── services/         # Scoring policy, rules evaluator, batch importer, ML inference service
│   ├── ml/                   # scikit-learn training pipeline (Logistic Regression & HistGradientBoosting)
│   ├── tests/                # Automated pytest suite (58 tests covering API, security, and data models)
│   ├── requirements.txt      # Python dependencies
│   └── .env.example          # Template for environment configuration
├── docs/
│   ├── DATA_MODEL.md         # Schema documentation, entity dictionaries, and Mermaid diagrams
│   └── DEMO_SCRIPT.md        # Step-by-step interactive demonstration guide
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI widgets (gauges, filters, charts, review timeline)
│   │   ├── pages/            # Dashboard, Transactions, Detail, Review Queue, Simulator, Monitoring
│   │   ├── services/         # Typed API client connecting to FastAPI backend with demo fallbacks
│   │   └── types/            # TypeScript data contracts matching backend schemas
│   ├── package.json          # Node.js dependencies
│   └── vite.config.ts        # Vite configuration with proxy to backend
└── README.md
```

---

## Prerequisites

- **Python**: Version 3.10, 3.11, or 3.12 (Python 3.12.10 tested)
- **Node.js**: Version 18.x or 20.x (Node 20.18.0 tested)
- **PowerShell** (Windows) or **Bash** (Linux / macOS)

---

## Environment Variables & Configuration

The application reads configuration from environment variables or a `.env` file in the `backend/` directory. Copy the provided template:

```powershell
Copy-Item backend\.env.example backend\.env
```

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `development` | Set to `development`, `staging`, `production`, or `test`. Production mode automatically disables `/dev-login` and demo seeding. |
| `DATABASE_URL` | `sqlite:///backend/upi_fraud_detection.db` | Absolute path SQLite database URL or PostgreSQL connection string. |
| `JWT_SECRET_KEY` | `upi_riskguard_jwt_super_secret_key_demo_2026` | Cryptographic secret for signing JWT access tokens (use `openssl rand -hex 32` in production). |
| `PSEUDONYM_SALT` | `upi_fraud_sec_salt_2026_demo` | Secret salt for irreversible pseudonymization of payer/payee VPAs, devices, and IPs. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated list of allowed frontend origins (wildcard `*` is strictly disallowed). |
| `THRESHOLD_ALLOW` | `30.0` | Scores `< 30.0` => Low Risk (`ALLOW` / `APPROVED`). |
| `THRESHOLD_CHALLENGE` | `70.0` | Scores `30.0 <= score < 70.0` => Medium/Elevated Risk (`CHALLENGE_OTP`). Scores `>= 70.0` => High/Critical Risk (`BLOCK`). |

---

## Quickstart Setup & Run Guide

### Step 1: Set Up Python Backend Virtual Environment

```powershell
# Navigate to project root
cd "c:\Users\rithe\OneDrive\Desktop\PROJECT\UPI FRAD"

# Create virtual environment
python -m venv backend\.venv

# Install backend dependencies
.\backend\.venv\Scripts\python -m pip install -r backend\requirements.txt
```

### Step 2: Set Up React Frontend

```powershell
cd frontend
npm install
cd ..
```

### Step 3: Run Database Migrations

Apply Alembic migrations to create the schema:

```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python -m alembic -c backend\alembic.ini upgrade head
```

### Step 4: Seed Synthetic Demo Transactions & Users

Populate the database with synthetic users, active models, heuristic rules, and realistic UPI transactions (with a distribution of low, medium, and critical risk):

```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python -m app.db.seed
```

*(Optional)* To retrain the scikit-learn models and refresh offline evaluation metrics:
```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python backend\ml\train.py
```

### Step 5: Start the Servers

Open two terminal sessions:

**Terminal 1 — FastAPI Backend Server (`http://127.0.0.1:8000`)**:
```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive Swagger API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- API Health Status: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

**Terminal 2 — React Vite Frontend (`http://127.0.0.1:5173`)**:
```powershell
cd frontend
npm run dev
```
- Web Application UI: [http://127.0.0.1:5173](http://127.0.0.1:5173)

---

## Running the Automated Test Suite

The test suite covers data models, API endpoints, permissions, scikit-learn ML workflows, and security/privacy protections:

```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python -m pytest backend\tests -v
```

**Status**: 58 passed, 0 failed across:
- `test_api.py`: Baseline endpoints and analytics
- `test_data_model.py`: Tokenization, entity separation, credential forbidding
- `test_endpoints_v1.py`: Full API lifecycle, batch import, review workflows, model monitoring
- `test_security_review.py`: CORS, security headers, password complexity, CSV formula injection, DoS file upload limits, SQL injection resistance, and dev-login production isolation

---

## Interactive Demo Walkthrough Script

Follow the step-by-step presentation script in [docs/DEMO_SCRIPT.md](file:///c:/Users/rithe/OneDrive/Desktop/PROJECT/UPI%20FRAD/docs/DEMO_SCRIPT.md):

1. **Sign In**:
   - Open [http://127.0.0.1:5173](http://127.0.0.1:5173).
   - Log in using seeded credentials (`analyst.priya` / `AnalystSecurePassword2026!` or click the quick-login preset).
2. **Explore Dashboard**:
   - Review live KPI summary cards, risk distribution histogram, channel breakdown, and 24h risk trend.
3. **Filter Transactions**:
   - Go to **Transactions**. Filter by **Risk Band: Critical** or search for handles like `paytm` or `okaxis`.
   - Notice that raw identifiers are masked (`v***m@okaxis`) and backed by irreversible salted tokens.
4. **Inspect Transaction Detail & Reasons**:
   - Open a transaction to inspect the **Risk Score Gauge** (e.g. `100.0 / 100`, tier: `CRITICAL`).
   - Review **Triggered Heuristic Rules** (velocity burst, amount spike, mule beneficiary) and **Top Contributing Factors** (explainable log-odds impact).
5. **Submit Analyst Review Outcome**:
   - In the triage panel, select determination (`CONFIRMED_FRAUD`, `LEGITIMATE`, or `INCONCLUSIVE`).
   - Add notes and click **Submit Determination**.
   - Notice that the triage outcome resolves the case and is preserved for offline model evaluation, while the original transaction score remains immutable.
6. **Score a Sample Transaction (Simulator)**:
   - Navigate to **Simulator**.
   - Load the **Suspected Account Takeover (ATO)** preset (high velocity, new device, elevated amount).
   - Click **Assess Risk & Score** to view the real-time scoring outcome and stable reason codes.
7. **Inspect Model Monitoring**:
   - Navigate to **Monitoring** to review the active candidate version (`v1.0.0-hgbc`), offline validation metrics (ROC-AUC `0.999`, PR-AUC `0.998`), data quality integrity checks, and feature drift indicators.

---

## Platform Status & Architectural Scope

### What Works End-to-End
- **Hybrid Scoring Engine**: Dynamic combination of machine learning inference (HistGradientBoosting / Logistic Regression) with configurable heuristic business rules and stable reason codes (`RC_VELOCITY_SPIKE_10M`, `RC_NEW_DEVICE_HIGH_VAL`, etc.).
- **Privacy & Security by Design**:
  - Salting and deterministic hashing for payer, payee, device, and IP identifiers (`tok_pay_...`, `tok_rcv_...`, `dev_tok_...`, `ip_hash_...`).
  - VPA display masking (`r***a@okhdfcbank`).
  - Passwords hashed using PBKDF2-HMAC-SHA256 with 260,000 iterations and 16-byte random salt.
  - Strict CORS policy (no wildcard with credentials).
  - Modern HTTP security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`, CSP).
  - CSV formula injection sanitization and upload payload ceiling (10MB).
- **Separation of Concerns**: Transaction logs, behavioral features, model risk scores, and analyst reviews are stored in independent normalized tables.
- **Explainable AI Signals**: Feature log-odds attributions and transparent heuristic point impacts.
- **Analyst Investigation Workflow**: Claiming, assigning, 3-way triage determinations (`CONFIRMED_FRAUD`, `LEGITIMATE`, `INCONCLUSIVE`), and audit event logging.
- **Model Lineage & Monitoring**: Version registry, comparative benchmarking, offline evaluation dataset export, data quality tracking, and feature drift telemetry.

### What is Simulated
- **Synthetic Transactions**: Transactions, amounts, and scenarios (e.g. Account Takeover, Phishing Drain) are generated using synthetic distributions representative of Indian UPI velocity and payment behavior.
- **Mock Banking Channels**: Payment flow endpoints simulate authorization requests rather than connecting to live banks.
- **Simulated Device & IP Fingerprints**: Hardware device tokens and IP hashes are generated deterministically for testing without collecting live user telemetry.

### Prerequisites Before Any Authorized Real-World Integration
Before connecting to any production banking network or authorized payment system:
1. **NPCI & PSP Gateway Certification**: Formal API integration with National Payments Corporation of India (NPCI) Common Library / PSP rails under authorized banking licenses.
2. **Hardware Security Module (HSM)**: Migration of cryptographic signing and tokenization keys to FIPS 140-2 Level 3 Hardware Security Modules.
3. **Regulatory & Compliance Alignment**: Complete compliance audit against RBI Master Directions on Digital Payment Security Controls, CERT-In cybersecurity mandates, and the Digital Personal Data Protection Act (DPDP Act).
4. **Infrastructure & Network Hardening**:
   - Enforce mTLS (mutual TLS) and dedicated leased line / VPN connectivity to payment switches.
   - WAF, DDoS mitigation, and distributed rate limiting (e.g. Redis token bucket).
   - Enterprise KMS / Vault integration for secret rotation.
5. **Real Ground-Truth Ingestion**: Integration with bank chargeback feeds and cybercrime portal reporting (NCRP) to provide verified labels for supervised model retraining.
