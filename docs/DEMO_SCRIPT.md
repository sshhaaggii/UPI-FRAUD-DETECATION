# Interactive Demo Walkthrough Script
## UPI Fraud Detection & Transaction Risk Scoring Platform

This script is designed for live demonstrations, technical presentations, and evaluation walkthroughs. It highlights the hybrid architecture: combining deterministic business policy rules with scikit-learn machine learning, explainability factors, privacy-preserving tokenization, and human-in-the-loop analyst investigation workflows.

---

### Prerequisites
Ensure both local servers are running:
- **Backend API**: `http://127.0.0.1:8000` (FastAPI)
- **Frontend App**: `http://127.0.0.1:5173` (React Vite)

---

### Phase 1: Authentication & Role-Based Access Control (RBAC)

1. **Open the App**:
   - Navigate to [`http://127.0.0.1:5173`](http://127.0.0.1:5173) in your web browser.
2. **Review Privacy & Demo Disclaimer**:
   - Notice the top amber banner highlighting that all transactions and identifiers are **100% synthetic and pseudonymized**, with zero real money movements or live banking credentials stored.
3. **Sign In**:
   - Click the top-right user profile icon or navigate to the login panel.
   - You can sign in using one of the pre-seeded role profiles:
     - **Fraud Analyst**: `analyst.priya` (or click Quick Login: *Priya Sharma - Senior Analyst*)
     - **Risk Supervisor**: `supervisor.arun`
     - **Compliance / Admin**: `admin.ops`
   - Observe that an authenticated Bearer token is issued and stored in memory.

---

### Phase 2: Operations Dashboard & Real-Time Monitoring

1. **KPI Summary Cards**:
   - Click **Dashboard** in the top navigation.
   - Point out the real-time summary cards:
     - **Total Volume (INR)**: Aggregated synthetic transaction value.
     - **Flagged Volume**: Monitored transfers held or blocked by risk policies.
     - **Review Queue Pending**: Flagged cases awaiting human-in-the-loop analyst triage.
     - **Fraud Anomaly Rate**: Percentage of transactions flagged by the hybrid scoring engine.
2. **Visual Distributions**:
   - Inspect the **Risk Score Distribution** histogram (Low: 0–29, Medium: 30–69, High: 70–89, Critical: 90–100).
   - Inspect the **Channel Breakdown** (P2P, P2M, QR Code, Collect Requests) and **24-Hour Hourly Trend**.

---

### Phase 3: Transaction Exploration & Multi-Field Filtering

1. **Navigate to Transactions**:
   - Click **Transactions** in the top navigation bar.
2. **Apply Dynamic Filters**:
   - **Filter by Risk Band**: Select **Critical** or **High** in the Risk Band dropdown. The table instantly filters to show elevated-risk payments.
   - **Filter by Channel**: Select **P2P** or **COLLECT_REQUEST**.
   - **Search Query**: Enter a search term, such as `paytm` or `okaxis`. Notice multi-column matching on transaction reference, payer/payee VPAs, and city.
3. **Observe Privacy Tokenization**:
   - Highlight that the table displays **masked VPAs** (`v***m@okaxis`) rather than raw personal handles.
   - Mention that behind the scenes, payer, payee, and device identifiers are tokenized using irreversible salted SHA-256 digests (`tok_pay_...`, `tok_rcv_...`, `dev_tok_...`).

---

### Phase 4: Transaction Detail, Risk Gauge & Explainability Breakdown

1. **Open a High-Risk Transaction**:
   - Click on any transaction marked with a red **CRITICAL** badge or click the **View Details** action button.
2. **Inspect the Risk Score Gauge**:
   - Observe the unified composite score (e.g., **100.0 / 100**), the assigned tier (**CRITICAL**), and the policy recommendation (**BLOCK**).
3. **Inspect the Heuristic Rule Breakdown**:
   - Review the **Triggered Heuristic Rules** panel:
     - `RULE_VELOCITY_10M` (+35.0 pts): Rapid burst velocity detected within a 10-minute window.
     - `RULE_NEW_DEVICE_HIGH_VAL` (+25.0 pts): Transfer executed from an unrecognized hardware device token.
     - `RULE_AMOUNT_SPIKE` (+25.0 pts): Transaction amount deviates significantly from the user's 30-day baseline.
     - `RULE_FLAGGED_BENEFICIARY` (+40.0 pts): Recipient handle is quarantined in the known mule beneficiary registry.
4. **Inspect Top Contributing Signals (Explainable AI)**:
   - Review the machine learning log-odds contribution bars showing how features like `txn_velocity_10m`, `amount_to_avg_ratio`, and `receiver_risk_flag` impacted the final prediction.

---

### Phase 5: Analyst Investigation & Review Determination

1. **Claim the Case**:
   - In the **Analyst Investigation Panel**, if the case is currently unassigned or `OPEN`, click **Claim Case**.
   - Observe the case status transition to `INVESTIGATING` and assigned to `Priya Sharma`.
2. **Submit a Triage Outcome**:
   - Enter investigator notes, for example:
     > *"Confirmed account takeover following rapid device switch and high-velocity fund transfer to an unverified beneficiary handle."*
   - Select one of the three standardized determinations:
     - **Confirmed Fraud** (Unauthorized ATO, credential theft, or malicious scam)
     - **Legitimate** (Verified authorized payment, false positive)
     - **Inconclusive** (Indeterminate, continuous monitoring required)
   - Click **Submit Determination**.
3. **Verify Audit Trail & Immutability Guarantee**:
   - Observe the green success confirmation.
   - Emphasize the key architecture guarantee: **the analyst review outcome resolves the triage case and stores ground-truth labels for offline model evaluation, but NEVER retroactively alters or rescores the original transaction record.**
   - Review the **Audit Event History** timeline displaying chronological records of when the case was flagged, claimed, and resolved.

---

### Phase 6: Real-Time Transaction Scoring Simulator

1. **Navigate to the Simulator**:
   - Click **Simulator / Score** in the top navigation bar.
2. **Scenario Preset Demonstration**:
   - Click **Load Preset: Suspected Account Takeover (ATO)**:
     - Amount: `₹48,500`
     - Channel: `P2P`
     - Device Changed: `Checked`
     - Location Changed: `Checked`
     - New Recipient: `Checked`
     - 10-Minute Velocity: `4`
   - Click **Assess Risk & Score**.
3. **Review Real-Time Output**:
   - A new transaction is created immediately with a unique reference (`UPI/YYYYMMDD/TXN...`).
   - The hybrid policy outputs:
     - **Risk Score**: `100.0 / 100`
     - **Risk Tier**: `CRITICAL`
     - **Suggested Action**: `BLOCK`
     - **Stable Reason Codes**: `RC_VELOCITY_SPIKE_10M`, `RC_NEW_DEVICE_HIGH_VAL`, `RC_SPENDING_ANOMALY_RATIO`, `RC_FLAGGED_MULE_BENEFICIARY`.
4. **Clean Baseline Demonstration**:
   - Click **Load Preset: Normal Low-Risk Payment** (`₹350`, `P2M`, `Bengaluru`).
   - Click **Assess Risk & Score**.
   - Notice the score drops to `0.0 / 100` (`LOW` risk, action: `ALLOW`).

---

### Phase 7: Model Monitoring & Offline Benchmarks

1. **Navigate to Model Monitoring**:
   - Click **Monitoring** in the top navigation bar.
2. **Inspect Model Lineage & Hyperparameters**:
   - View the active candidate version: `v1.0.0-hgbc` (`HistGradientBoostingClassifier`).
   - Inspect the training window and validation metrics (ROC-AUC `0.999`, PR-AUC `0.998`, Precision `0.982`, Recall `0.989`).
3. **Compare Model Candidates**:
   - Review the comparative benchmark table contrasting:
     1. Heuristic Rules Baseline (deterministic)
     2. Logistic Regression (`v1.0.0-logistic`, linear log-odds interpretable)
     3. HistGradientBoostingClassifier (`v1.0.0-hgbc`, nonlinear tree-based)
4. **Data Quality & Feature Drift Indicators**:
   - Inspect the live data quality integrity telemetry and feature distribution drift metrics.
   - Point out the governance notice explaining why supervised precision/recall metrics are marked unavailable on real-time unlabelled streams until analyst ground-truth labels are finalized.

---

### Summary of What Was Demonstrated
- **Hybrid Scoring**: ML model inference combined with policy thresholds and stable reason codes.
- **Privacy by Design**: Irreversible salted tokenization, VPA masking, and zero sensitive credential collection.
- **Explainability**: Clear rule triggers and positive/negative log-odds feature contributions.
- **Auditability**: Immutable audit trail tracking every score, rule modification, and analyst decision.
