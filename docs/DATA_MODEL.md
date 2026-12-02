# Database Schema & Data Model Documentation

## 1. Overview & Architectural Principles

The **UPI Fraud Detection and Transaction Risk Scoring** platform implements a normalized, audit-compliant relational schema adhering to strict privacy and data isolation standards:

- **Strict Entity Separation**: Core transaction records, computed behavioral features, machine learning risk scores, analyst investigation outcomes, and audit logs are stored in distinct database entities.
- **Privacy by Design & Pseudonymization**: Payer and payee identifiers, device hardware IDs, and client IP addresses are cryptographically tokenized (`tok_pay_...`, `tok_rcv_...`, `dev_tok_...`, `ip_hash_...`) with reversible VPA masking (`r***a@okhdfcbank`) for display.
- **Zero Plaintext Credentials**: UPI PINs, OTPs, CVVs, and banking passwords are never stored or processed. Internal staff passwords use salted PBKDF2-HMAC-SHA256 hashes.
- **Academic / Synthetic Scope**: 100% synthetic data simulating realistic Indian UPI patterns with zero live banking or real customer PII.
- **Versioned Database Migrations**: Managed via **Alembic** (`backend/alembic`).

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigned_to
    USERS ||--o{ ANALYST_REVIEWS : reviews
    MODEL_VERSIONS ||--o{ RISK_SCORES : scores_with

    TRANSACTIONS ||--|| TRANSACTION_FEATURES : computes
    TRANSACTIONS ||--|| RISK_SCORES : evaluates
    TRANSACTIONS ||--o{ ANALYST_REVIEWS : triggers
    TRANSACTIONS ||--o{ AUDIT_EVENTS : logs

    ROLES {
        string id PK
        string name UK
        string description
        datetime created_at
    }

    USERS {
        string id PK
        string username UK
        string email_hash
        string hashed_password
        string full_name
        string role_id FK
        boolean is_active
        datetime last_login_at
        datetime created_at
        datetime updated_at
    }

    TRANSACTIONS {
        string id PK
        string txn_reference UK
        string payer_token
        string payee_token
        string masked_payer_vpa
        string masked_payee_vpa
        float amount
        string currency
        string channel
        string device_fingerprint_token
        string ip_hash
        string location_city
        datetime timestamp
        string status
        string scenario_type
    }

    TRANSACTION_FEATURES {
        string id PK
        string transaction_id FK,UK
        int hour_of_day
        int day_of_week
        boolean is_weekend
        boolean device_changed
        boolean location_changed
        float sender_avg_amount_30d
        float amount_to_avg_ratio
        int txn_velocity_10m
        int txn_velocity_1h
        boolean is_new_recipient
        boolean receiver_risk_flag
        float geo_distance_km
        json raw_features_json
        datetime computed_at
    }

    RISK_SCORES {
        string id PK
        string transaction_id FK,UK
        string model_version_id FK
        float risk_score
        string risk_tier
        float ml_probability
        float rule_score
        string recommendation
        json triggered_rules
        json top_factors
        float evaluation_latency_ms
        datetime assessed_at
    }

    ANALYST_REVIEWS {
        string id PK
        string transaction_id FK
        string risk_score_id FK
        string analyst_id FK
        string severity
        string review_status
        string decision
        string priority
        text analyst_notes
        string action_taken
        datetime reviewed_at
        datetime created_at
        datetime updated_at
    }

    MODEL_VERSIONS {
        string id PK
        string version_tag UK
        string algorithm_name
        string description
        int training_dataset_size
        float fraud_ratio
        json metrics
        json hyperparameters
        json feature_list
        string artifact_path
        boolean is_active
        datetime created_at
        datetime retired_at
    }

    AUDIT_EVENTS {
        string id PK
        string event_type
        string actor_type
        string actor_id
        string entity_type
        string entity_id
        string ip_hash
        json event_data
        datetime timestamp
    }

    RULE_DEFINITIONS {
        string rule_code PK
        string rule_name
        string description
        string category
        float score_impact
        json parameters
        boolean is_active
        datetime updated_at
    }
```

---

## 3. Data Dictionary

### 3.1 `roles`
Defines role-based access control (RBAC) tiers for fraud management personnel.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID identifier |
| `name` | VARCHAR(50) | UNIQUE, NOT NULL | Role name (`ROLE_ADMIN`, `ROLE_ANALYST`, `ROLE_SUPERVISOR`, `ROLE_SYSTEM`) |
| `description` | VARCHAR(255) | NULLABLE | Human-readable role permissions description |
| `created_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Record creation timestamp |

### 3.2 `users`
System actors and fraud analysts. Stores salted PBKDF2 password hashes; never plain text.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID identifier |
| `username` | VARCHAR(80) | UNIQUE, NOT NULL | Unique login handle (e.g. `analyst.priya`) |
| `email_hash` | VARCHAR(64) | INDEX, NULLABLE | Pseudonymized email hash |
| `hashed_password` | VARCHAR(255) | NOT NULL | PBKDF2-HMAC-SHA256 salted hash |
| `full_name` | VARCHAR(120) | NOT NULL | Synthetic staff display name |
| `role_id` | VARCHAR(36) | FOREIGN KEY (`roles.id`) | Assigned role reference |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account state |
| `last_login_at` | TIMESTAMP WITH TIME ZONE | NULLABLE | Last authenticated session |
| `created_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Account creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Account update timestamp |

### 3.3 `transactions`
The core financial transfer log. Uses tokenized pseudonyms for all sensitive identifiers.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | Internal UUID |
| `txn_reference` | VARCHAR(64) | UNIQUE, NOT NULL, INDEX | Unique banking transfer reference (`UPI/20261124/TXN...`) |
| `payer_token` | VARCHAR(64) | INDEX, NOT NULL | Deterministic pseudonym for payer (`tok_pay_...`) |
| `payee_token` | VARCHAR(64) | INDEX, NOT NULL | Deterministic pseudonym for payee (`tok_rcv_...`) |
| `masked_payer_vpa` | VARCHAR(120) | INDEX, NOT NULL | Masked VPA for safe display (`r***a@okhdfcbank`) |
| `masked_payee_vpa` | VARCHAR(120) | INDEX, NOT NULL | Masked VPA for safe display (`s***y@icici`) |
| `amount` | FLOAT | NOT NULL, CHECK (`amount > 0 AND amount <= 500000`) | Transfer amount in INR (sensible limits enforced) |
| `currency` | VARCHAR(3) | DEFAULT 'INR' | ISO 4217 currency code |
| `channel` | VARCHAR(30) | DEFAULT 'P2P' | UPI Channel (`P2P`, `P2M`, `QR_CODE`, `COLLECT_REQUEST`) |
| `device_fingerprint_token` | VARCHAR(64) | NULLABLE | Tokenized device hardware signature (`dev_tok_...`) |
| `ip_hash` | VARCHAR(64) | NULLABLE | Hashed client IP address (`ip_hash_...`) |
| `location_city` | VARCHAR(64) | DEFAULT 'Bengaluru' | Simulated originating metro city |
| `timestamp` | TIMESTAMP WITH TIME ZONE | INDEX, NOT NULL | Transaction origination time |
| `status` | VARCHAR(30) | DEFAULT 'APPROVED' | State (`APPROVED`, `CHALLENGED_OTP`, `BLOCKED`, `SETTLED`) |
| `scenario_type` | VARCHAR(50) | DEFAULT 'NORMAL' | Synthetic scenario (`NORMAL`, `ACCOUNT_TAKEOVER`, etc.) |

### 3.4 `transaction_features`
Separately stored mathematical and behavioral signals extracted for machine learning inference.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID |
| `transaction_id` | VARCHAR(36) | UNIQUE, INDEX, FK (`transactions.id`) | 1:1 foreign key reference |
| `hour_of_day` | INTEGER | 0 - 23 | Time of day |
| `day_of_week` | INTEGER | 0 - 6 | Day of week |
| `is_weekend` | BOOLEAN | NOT NULL | Weekend indicator |
| `device_changed` | BOOLEAN | NOT NULL | Flag if originating device != user's primary device |
| `location_changed` | BOOLEAN | NOT NULL | Flag if city != user's primary city |
| `sender_avg_amount_30d` | FLOAT | NOT NULL | User's 30-day baseline average transfer amount |
| `amount_to_avg_ratio` | FLOAT | NOT NULL | Ratio of current amount to 30-day average |
| `txn_velocity_10m` | INTEGER | NOT NULL | Transfer count by sender within past 10 minutes |
| `txn_velocity_1h` | INTEGER | NOT NULL | Transfer count by sender within past 1 hour |
| `is_new_recipient` | BOOLEAN | NOT NULL | First time transferring to this payee token |
| `receiver_risk_flag` | BOOLEAN | NOT NULL | Beneficiary token flagged in scam registry |
| `geo_distance_km` | FLOAT | NULLABLE | Distance between current location and baseline |
| `raw_features_json` | JSON | DEFAULT '{}' | Complete input feature dictionary |
| `computed_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Feature extraction timestamp |

### 3.5 `risk_scores`
Separately stored risk engine evaluation outputs, combining ML inferences and rule evaluations.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID |
| `transaction_id` | VARCHAR(36) | UNIQUE, INDEX, FK (`transactions.id`) | 1:1 foreign key reference |
| `model_version_id` | VARCHAR(36) | INDEX, FK (`model_versions.id`) | Exact model version used for scoring |
| `risk_score` | FLOAT | 0.0 - 100.0 | Composite hybrid risk score |
| `risk_tier` | VARCHAR(20) | NOT NULL | Categorical risk (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `ml_probability` | FLOAT | 0.0 - 1.0 | Pure scikit-learn model fraud probability |
| `rule_score` | FLOAT | NOT NULL | Additive points triggered by heuristic rules |
| `recommendation` | VARCHAR(30) | NOT NULL | Decision (`ALLOW`, `CHALLENGE_OTP`, `BLOCK`) |
| `triggered_rules` | JSON | DEFAULT '[]' | List of triggered rules with code and impact points |
| `top_factors` | JSON | DEFAULT '[]' | Top explainability factors contributing to score |
| `evaluation_latency_ms` | FLOAT | DEFAULT 0.0 | Scoring execution duration in milliseconds |
| `assessed_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Scoring timestamp |

### 3.6 `analyst_reviews`
Investigation workflow records created when elevated transactions require triage.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID |
| `transaction_id` | VARCHAR(36) | INDEX, FK (`transactions.id`) | Transaction under review |
| `risk_score_id` | VARCHAR(36) | INDEX, FK (`risk_scores.id`) | Corresponding risk score |
| `analyst_id` | VARCHAR(36) | INDEX, FK (`users.id`) | Assigned analyst (nullable for open queue) |
| `severity` | VARCHAR(20) | DEFAULT 'HIGH' | Alert severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `review_status` | VARCHAR(30) | INDEX, DEFAULT 'OPEN' | Workflow status (`OPEN`, `INVESTIGATING`, `RESOLVED`, `CLOSED`) |
| `decision` | VARCHAR(30) | NULLABLE | Analyst determination (`CONFIRMED_FRAUD`, `FALSE_POSITIVE`, `WHITELISTED`) |
| `priority` | VARCHAR(20) | DEFAULT 'MEDIUM' | Queue priority |
| `analyst_notes` | TEXT | NULLABLE | Free-form notes from fraud analyst |
| `action_taken` | VARCHAR(50) | NULLABLE | Action taken (`BLOCK_PAYEE_TOKEN`, `CHALLENGE_SUBSEQUENT`, `NONE`) |
| `reviewed_at` | TIMESTAMP WITH TIME ZONE | NULLABLE | Timestamp when resolution was recorded |
| `created_at` | TIMESTAMP WITH TIME ZONE | INDEX, NOT NULL | Record creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Record update timestamp |

### 3.7 `model_versions`
Audit log and registry of ML model artifacts and hyperparameter configurations.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID |
| `version_tag` | VARCHAR(50) | UNIQUE, INDEX, NOT NULL | Semantic version string (e.g. `v1.0.0-hgbc`) |
| `algorithm_name` | VARCHAR(120) | NOT NULL | Classifier name (`HistGradientBoostingClassifier + ColumnTransformer`) |
| `description` | VARCHAR(255) | NULLABLE | Release description |
| `training_dataset_size` | INTEGER | DEFAULT 30000 | Number of samples in training run |
| `fraud_ratio` | FLOAT | DEFAULT 0.045 | Synthetic fraud prevalence in training data |
| `metrics` | JSON | DEFAULT '{}' | Benchmark metrics (ROC-AUC, PR-AUC, F1, Recall) |
| `hyperparameters` | JSON | DEFAULT '{}' | Model hyperparameter configuration |
| `feature_list` | JSON | DEFAULT '[]' | Ordered feature names expected by pipeline |
| `artifact_path` | VARCHAR(255) | NULLABLE | Filepath to serialized `.joblib` model pipeline |
| `is_active` | BOOLEAN | DEFAULT TRUE | True for the current active production model |
| `created_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Model registration timestamp |
| `retired_at` | TIMESTAMP WITH TIME ZONE | NULLABLE | Model decommissioning timestamp |

### 3.8 `audit_events`
Immutable append-only audit trail capturing transaction scoring, analyst decisions, and rule updates.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | UUID |
| `event_type` | VARCHAR(60) | INDEX, NOT NULL | Event name (`TRANSACTION_SCORED`, `ANALYST_REVIEW_DECISION`, etc.) |
| `actor_type` | VARCHAR(30) | NOT NULL | Originator type (`SYSTEM`, `ANALYST`, `ADMIN`, `API_CLIENT`) |
| `actor_id` | VARCHAR(64) | NULLABLE | User ID or daemon identifier |
| `entity_type` | VARCHAR(50) | INDEX, NOT NULL | Target entity (`TRANSACTION`, `RISK_SCORE`, `ANALYST_REVIEW`) |
| `entity_id` | VARCHAR(64) | INDEX, NULLABLE | Target entity UUID |
| `ip_hash` | VARCHAR(64) | NULLABLE | Originating client IP hash |
| `event_data` | JSON | DEFAULT '{}' | Event details / payload snapshot |
| `timestamp` | TIMESTAMP WITH TIME ZONE | INDEX, NOT NULL | Event timestamp |

---

## 4. Database Migrations (Alembic)

Database schema evolution is managed via **Alembic** in `backend/alembic`:

- **Configuration**: `backend/alembic.ini` and `backend/alembic/env.py` dynamically resolve `settings.DATABASE_URL` (SQLite file or PostgreSQL).
- **Run migrations**:
  ```bash
  cd backend
  alembic upgrade head
  ```
- **Generate new migration after model changes**:
  ```bash
  cd backend
  alembic revision --autogenerate -m "describe_changes"
  ```

---

## 5. Seed Data Generation

The seed module (`backend/app/db/seed.py`) populates realistic test data across all tiers:

```bash
# Run seed script directly
python backend/app/db/seed.py

# Or call API endpoint
curl -X POST http://localhost:8000/api/v1/simulator/seed-demo-data?force=true
```

### Risk Distribution in Seed Data
1. **Low Risk (~65%)**: Daily purchases (groceries, peer splits, merchant dining) within user average amount, recognized devices, normal hours, risk scores 5–25, status `APPROVED`.
2. **Medium Risk (~18%)**: Moderate spending anomalies (3.5x average), first-time transfer to new merchant, evening transfers, risk scores 40–60, status `CHALLENGED_OTP`.
3. **High / Critical Risk (~17%)**: Realistic fraud scenarios:
   - **Account Takeover**: Device hardware shift + IP geolocation jump + ₹85,000 off-hours transfer.
   - **Phishing / Fake QR Scam**: High amount transfer to reported mule VPA.
   - **Velocity Burst Attack**: 5+ transfers in < 4 minutes attempting balance drainage.
   - **Flagged Mule Funnel**: Beneficiary listed in community scam registry.
