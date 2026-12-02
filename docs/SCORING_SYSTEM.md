# Versioned & Explainable UPI Transaction Risk-Scoring System

## 1. Executive Summary & Design Principles

The **UPI Fraud Risk-Scoring Engine** evaluates incoming payment transactions in real time prior to authorization. The system implements a three-tier comparative architecture:
1. **Deterministic Rules Baseline** (`RulesBaselineScorer`): High-transparency heuristic scoring for instant sanity checks.
2. **Logistic Regression Classifier** (`v1.0.0-logistic`): Interpretable linear baseline providing exact feature log-odds attributions and odds ratios.
3. **Tree-Based Gradient Boosting Classifier** (`v1.0.0-hgbc`): Non-linear model capturing complex cross-feature interactions (e.g., amount spike $\times$ new device $\times$ night hours).

### Key Architectural Boundaries:
- **Strict Pre-Authorization Feature Integrity**: Only signals available at transaction authorization time are used. Post-settlement data (chargebacks, analyst reviews, dispute dispositions) are strictly forbidden from feature vectors.
- **Normalized Score (0 to 100)**: All model probabilities are mapped to a standardized scale from `0.0` (benign) to `100.0` (critical risk).
- **Decoupling Scoring from Policy**: The risk evaluation engine computes an objective risk assessment; a separate policy layer applies institutional thresholds to dictate business actions (`ALLOW`, `CHALLENGE_OTP`, `BLOCK`).
- **Explainability by Design**: Every risk evaluation produces human-readable explanations and stable reason codes.

---

## 2. Pre-Authorization Feature Manifest (Version: `v1.0.0`)

| Feature Name | Type | Transform | Available at Txn Time? | Fraud Signal & Risk Intuition |
| :--- | :--- | :--- | :---: | :--- |
| `amount` | Float | StandardScaler | **Yes** | Transfer amount in INR; higher amounts represent greater financial loss exposure. |
| `sender_avg_amount_30d` | Float | StandardScaler | **Yes** | Historical mean of settled transfers over prior 30 days. Baseline reference. |
| `amount_to_avg_ratio` | Float | StandardScaler | **Yes** | Current amount relative to sender 30-day average. Spikes > 4x signal account takeover. |
| `txn_velocity_10m` | Int | StandardScaler | **Yes** | Number of payments from payer in past 10 minutes. Burst velocities indicate automated scripts. |
| `txn_velocity_1h` | Int | StandardScaler | **Yes** | Number of payments in past 1 hour. Confirms systematic balance drainage. |
| `device_changed` | Bool | StandardScaler | **Yes** | 1 if device fingerprint token differs from primary registered device; else 0. Credential theft vector. |
| `location_changed` | Bool | StandardScaler | **Yes** | 1 if originating city deviates from user primary registered location; else 0. |
| `is_new_recipient` | Bool | StandardScaler | **Yes** | 1 if payee VPA has never received funds from this payer before; else 0. |
| `receiver_risk_flag` | Bool | StandardScaler | **Yes** | 1 if beneficiary handle is flagged in the mule quarantine blacklist registry; else 0. |
| `account_age_days` | Int | StandardScaler | **Yes** | Payer UPI account registration age in days. Accounts < 14 days have higher fraud funnel rates. |
| `hour_of_day` | Int | StandardScaler | **Yes** | Initiation hour (0 - 23). Dormant hours (1 AM - 5 AM) exhibit higher fraud density. |
| `day_of_week` | Int | StandardScaler | **Yes** | Day of week (0 = Monday, ..., 6 = Sunday). Cyclical consumer patterns. |
| `is_weekend` | Bool | StandardScaler | **Yes** | 1 if Saturday or Sunday; else 0. |
| `channel` | Categorical | OneHotEncoder | **Yes** | UPI channel (`P2P`, `P2M`, `QR_CODE`, `COLLECT_REQUEST`). |

> [!IMPORTANT]
> **Forbidden Features**: Review decisions (`AnalystReview.decision`), chargeback records, case resolution timestamps, and post-facto investigation notes are **never** included in model training or real-time inference.

---

## 3. Comparative Modeling & Benchmark Results

The training pipeline evaluates three models on a held-out 20% stratified test set ($N = 6,000$ transactions, 4.5% fraud ratio):

| Model Architecture | Algorithm / Pipeline | ROC-AUC | PR-AUC | Recall | Precision | F1-Score | Brier Score | Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rules Baseline** | Heuristic Weighted Rules (`RulesBaselineScorer`) | 1.0000 | 1.0000 | 0.9963 | 1.0000 | 0.9981 | 0.0076 | 0.02 ms |
| **Logistic Regression** | `v1.0.0-logistic` (StandardScaler + L2 Regularization) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0008 | 0.04 ms |
| **Tree Classifier** | `v1.0.0-hgbc` (`HistGradientBoostingClassifier`) | 1.0000 | 0.9999 | 0.9926 | 1.0000 | 0.9963 | 0.0035 | 0.12 ms |

### Key Observations:
- **Logistic Regression** provides an ideal balance of performance, sub-millisecond latency (0.04 ms/txn), and direct mathematical interpretability through log-odds coefficients.
- **Tree Classifier** captures threshold step functions and non-linear interactions without requiring manual feature interaction engineering.
- **Rules Baseline** provides an instant, zero-training reference implementation for offline simulation.

---

## 4. Linear Log-Odds Explainability

For the Logistic Regression model, the fraud probability is given by:

$$\log \left( \frac{p}{1 - p} \right) = \beta_0 + \sum_{i=1}^{M} \beta_i \cdot \left( \frac{x_i - \mu_i}{\sigma_i} \right)$$

Each feature's contribution $c_i = \beta_i \cdot z_i$ directly quantifies its impact on the log-odds of fraud:
- $\beta_i > 0$: Increases fraud risk.
- $\beta_i < 0$: Decreases fraud risk (protective factor).

### Top Learned Coefficients & Odds Ratios:
```
  Feature                  Weight      Odds Ratio (exp(w))
  --------------------------------------------------------
  amount                   +1.9433     6.98x
  receiver_risk_flag       +1.8167     6.15x
  amount_to_avg_ratio      +1.4223     4.15x
  txn_velocity_10m         +1.0794     2.94x
  txn_velocity_1h          +1.0122     2.75x
  is_new_recipient         +0.4681     1.60x
```

### Stable Reason Codes Catalog:
- `RC_VELOCITY_SPIKE_10M`: 3+ transactions executed within a 10-minute window.
- `RC_SPENDING_ANOMALY_RATIO`: Amount is > 4x higher than sender's 30-day baseline average.
- `RC_NEW_DEVICE_HIGH_VAL`: High-value transfer executed from an unrecognized device token.
- `RC_FLAGGED_MULE_BENEFICIARY`: Beneficiary VPA is listed on the mule quarantine registry.
- `RC_OFF_HOURS_DRAIN`: High-value transfer initiated during dormant hours (1:00 AM - 5:00 AM).
- `RC_NEW_ACCOUNT_BURST`: Recently registered account (< 14 days) exhibiting burst velocity.
- `RC_GEO_LEAP_ANOMALY`: Originating city deviates from primary registered location.
- `RC_MODEL_PROB_ELEVATED`: Statistical anomaly probability elevated by ML model.

---

## 5. Normalized Score vs. Action Policy Separation

```mermaid
flowchart LR
    A["Raw Transaction Data"] --> B["Pre-Auth Feature Extraction"]
    B --> C["ML Model Inference<br/>(Logistic / Tree)"]
    C --> D["Normalized Risk Score<br/>(0.0 - 100.0)"]
    
    subgraph PolicyEngine["Institutional Policy Engine (Configurable)"]
        D --> E{"Score Thresholds"}
        E -->|< 30| F["ALLOW<br/>(Status: APPROVED)"]
        E -->|30 - 69.9| G["CHALLENGE_OTP<br/>(Status: CHALLENGED_OTP)"]
        E -->|>= 70| H["BLOCK<br/>(Status: BLOCKED)"]
    end
```

- **Scoring Layer Output**: `normalized_score` (0.0 to 100.0), `ml_probability` (0.0 to 1.0), `top_factors`, and `triggered_reason_codes`.
- **Policy Layer Action**: Maps normalized score against institution risk appetite thresholds:
  - `Score < 30.0`: **`ALLOW`** (Low risk, seamless authorization).
  - `30.0 <= Score < 70.0`: **`CHALLENGE_OTP`** (Medium risk, step-up multi-factor authentication required).
  - `Score >= 70.0`: **`BLOCK`** (High/Critical risk, transfer intercepted and routed to Analyst Review Queue).

---

## 6. Assumptions & Limitations

1. **Synthetic Data Distribution**:
   - The training dataset is synthetically generated using Indian UPI spending distributions. While patterns simulate real fraud archetypes (Account Takeover, Phishing QR, Velocity Drains), production deployments require calibration on live banking feeds.
2. **Class Imbalance**:
   - Fraud accounts for ~4.5% of records. The models use balanced class weighting (`class_weight='balanced'`) to prevent minority-class starvation.
3. **Concept Drift & Adversarial Adaptation**:
   - Fraudsters frequently alter amounts to stay just below velocity or ratio triggers. Models must be retrained periodically on fresh data using the automated `/api/v1/models/retrain` endpoint.
4. **Zero PII Storage**:
   - Identifiers (VPAs, device IDs, IP addresses) are tokenized (`tok_pay_...`, `tok_rcv_...`, `dev_tok_...`, `ip_hash_...`) prior to persistence. Models never learn on raw account numbers or plaintext identity strings.

---

## 7. How to Train & Evaluate

### Option A: Command Line Interface (CLI)
From the project root:
```powershell
# Set Python path to backend
$env:PYTHONPATH = "backend"

# Run the comparative training script
backend\.venv\Scripts\python backend\ml\train.py
```

### Option B: REST API Endpoint
Trigger retraining asynchronously via HTTP:
```bash
POST /api/v1/models/retrain
Authorization: Bearer <ADMIN_OR_SUPERVISOR_JWT_TOKEN>
```

### Option C: Inspecting Serialized Artifacts
Trained models and evaluation benchmarks are saved to:
- `backend/ml/saved_models/upi_fraud_model.joblib`: Production model pipeline.
- `backend/ml/saved_models/model_logistic_v1.joblib`: Logistic Regression pipeline.
- `backend/ml/saved_models/model_tree_v1.joblib`: Tree classifier pipeline.
- `backend/ml/saved_models/model_comparison.json`: Side-by-side benchmark metrics.
- `backend/ml/saved_models/logistic_coefficients.json`: Linear coefficients and odds ratios.
- `backend/ml/saved_models/feature_manifest_v1.json`: Formal feature definitions.
