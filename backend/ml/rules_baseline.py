"""
Deterministic Rules-Based Scoring Baseline for UPI Transactions.
Serves as an interpretable baseline benchmark against machine learning models.
Only evaluates transaction-time features.
"""

from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd


class RulesBaselineScorer:
    """
    Evaluates transactions using heuristic rule weights to establish
    an interpretable non-ML baseline for model comparison.
    Adheres to scikit-learn estimator conventions (predict, predict_proba).
    """

    def __init__(self, decision_threshold: float = 0.50):
        self.decision_threshold = decision_threshold
        self.name = "RulesBaseline (Heuristic Scoring)"

    def evaluate_single(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluates a single transaction dictionary and returns normalized score (0-100),
        probability proxy (0-1), and triggered rules.
        """
        amount = float(row.get("amount", 0.0))
        avg_amt = float(row.get("sender_avg_amount_30d", 1500.0))
        ratio = float(row.get("amount_to_avg_ratio", amount / max(avg_amt, 1.0)))
        vel_10m = int(row.get("txn_velocity_10m", 0))
        vel_1h = int(row.get("txn_velocity_1h", 0))
        hour = int(row.get("hour_of_day", 12))
        dev_changed = int(row.get("device_changed", 0))
        loc_changed = int(row.get("location_changed", 0))
        rcv_flag = int(row.get("receiver_risk_flag", 0))
        account_age = int(row.get("account_age_days", 365))

        triggered = []
        score = 0.0

        # Rule 1: High velocity burst within 10 minutes
        if vel_10m >= 3:
            pts = 35.0 if vel_10m >= 5 else 25.0
            score += pts
            triggered.append({
                "rule": "RULE_VELOCITY_10M",
                "impact": pts,
                "description": f"Rapid velocity: {vel_10m} transfers in 10 minutes"
            })

        # Rule 2: Amount deviation compared to 30-day baseline
        if ratio >= 4.0:
            pts = 30.0 if ratio >= 10.0 else 20.0
            score += pts
            triggered.append({
                "rule": "RULE_AMOUNT_SPIKE",
                "impact": pts,
                "description": f"Transfer amount is {ratio:.1f}x higher than 30-day average"
            })

        # Rule 3: Unrecognized device hardware token with high value
        if dev_changed == 1 and amount >= 15000.0:
            score += 25.0
            triggered.append({
                "rule": "RULE_NEW_DEVICE_HIGH_VAL",
                "impact": 25.0,
                "description": f"Unrecognized hardware device transfer exceeding ₹15,000"
            })

        # Rule 4: Flagged mule beneficiary handle
        if rcv_flag == 1:
            score += 45.0
            triggered.append({
                "rule": "RULE_FLAGGED_MULE_BENEFICIARY",
                "impact": 45.0,
                "description": "Beneficiary VPA is flagged in mule quarantine registry"
            })

        # Rule 5: Geographic leap anomaly
        if loc_changed == 1:
            score += 15.0
            triggered.append({
                "rule": "RULE_GEO_ANOMALY",
                "impact": 15.0,
                "description": "Originating location deviates from primary registered city"
            })

        # Rule 6: Off-hours high value transfer (1 AM - 5 AM)
        if hour in [1, 2, 3, 4, 5] and amount >= 25000.0:
            score += 20.0
            triggered.append({
                "rule": "RULE_NIGHT_HIGH_VAL",
                "impact": 20.0,
                "description": f"High value transfer (₹{amount:,.2f}) initiated at {hour:02d}:00 off-peak hours"
            })

        # Rule 7: New account velocity (< 14 days)
        if account_age < 14 and vel_10m >= 2:
            score += 20.0
            triggered.append({
                "rule": "RULE_NEW_ACCOUNT_BURST",
                "impact": 20.0,
                "description": f"Account age ({account_age} days) exhibiting burst transfer velocity"
            })

        normalized_score = round(min(max(score, 0.0), 100.0), 1)
        prob = round(normalized_score / 100.0, 4)

        return {
            "score": normalized_score,
            "probability": prob,
            "triggered_rules": triggered
        }

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Computes 2D probability array [[1-p, p], ...] matching scikit-learn predict_proba contract.
        """
        records = X.to_dict(orient="records")
        probas = []
        for r in records:
            res = self.evaluate_single(r)
            p = res["probability"]
            probas.append([1.0 - p, p])
        return np.array(probas)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Returns binary fraud predictions based on decision threshold.
        """
        probas = self.predict_proba(X)[:, 1]
        return (probas >= self.decision_threshold).astype(int)
