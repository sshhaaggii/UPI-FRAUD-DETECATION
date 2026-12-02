"""
UPI Transaction Synthetic Dataset Generator.
Generates realistic Indian UPI transactions with injected fraud patterns for training & benchmarking.
No real PII or live banking data is ever used.
"""

import random
import uuid
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

COMMON_BANKS = ["okhdfcbank", "okaxis", "okicici", "oksbi", "paytm", "ybl", "upi"]
CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"]
CHANNELS = ["P2P", "P2M", "QR_CODE", "COLLECT_REQUEST"]

POPULAR_MERCHANTS = [
    "swiggy@icici", "zomato@okhdfcbank", "uber@axisbank", "amazon.pay@apl",
    "blinkit@icici", "dmart.retail@hdfcbank", "jiomart@paytm", "irctc@sbi"
]

FIRST_NAMES = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Ananya", "Rohan", "Neha", "Aditya", "Pooja", "Arjun", "Kavita"]
LAST_NAMES = ["Sharma", "Verma", "Patel", "Singh", "Gupta", "Rao", "Nair", "Iyer", "Reddy", "Mehta"]


def generate_synthetic_upi_dataset(num_records: int = 25000, fraud_ratio: float = 0.04, random_seed: int = 42) -> pd.DataFrame:
    """
    Generate synthetic UPI transactions containing both normal spending and realistic fraud scenarios.
    """
    np.random.seed(random_seed)
    random.seed(random_seed)

    # Pre-generate a pool of 200 regular synthetic users
    users = []
    for i in range(200):
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        clean_handle = name.lower().replace(" ", ".") + str(random.randint(10, 99))
        bank = random.choice(COMMON_BANKS)
        vpa = f"{clean_handle}@{bank}"
        primary_device = f"DEV_{uuid.uuid4().hex[:8].upper()}"
        primary_city = random.choice(CITIES)
        avg_amt = float(np.random.lognormal(mean=6.5, sigma=0.8)) # typical ~ ₹500 - ₹3000
        avg_amt = max(100.0, min(avg_amt, 15000.0))
        account_age_days = random.randint(45, 1825)
        users.append({
            "user_id": f"USR_{i+1:04d}",
            "name": name,
            "vpa": vpa,
            "primary_device": primary_device,
            "primary_city": primary_city,
            "avg_amount": round(avg_amt, 2),
            "account_age_days": account_age_days
        })

    records = []
    base_time = datetime(2026, 11, 1, 0, 0, 0)
    target_fraud_count = int(num_records * fraud_ratio)
    target_normal_count = num_records - target_fraud_count

    # 1. Generate Normal Transactions
    for _ in range(target_normal_count):
        user = random.choice(users)
        
        # Temporal distributions: mostly daytime 7 AM to 11 PM
        hour_weights = [1, 1, 1, 1, 1, 2, 4, 6, 7, 8, 8, 8, 7, 6, 6, 6, 7, 8, 8, 6, 4, 3, 2, 1]
        hour = random.choices(range(24), weights=hour_weights)[0]
        random_minute = random.randint(0, 59)
        random_second = random.randint(0, 59)
        day_offset = random.randint(0, 15)
        txn_time = base_time + timedelta(days=day_offset, hours=hour, minutes=random_minute, seconds=random_second)

        # Amount distribution around user's typical average
        amount_factor = np.random.lognormal(mean=0.0, sigma=0.45)
        amount = round(max(10.0, min(user["avg_amount"] * amount_factor, 50000.0)), 2)

        # Normal transaction channels
        channel = random.choices(CHANNELS, weights=[0.40, 0.35, 0.22, 0.03])[0]
        
        if channel in ["P2M", "QR_CODE"] and random.random() < 0.65:
            receiver_vpa = random.choice(POPULAR_MERCHANTS)
            is_new_recipient = 0
            receiver_risk_flag = 0
        else:
            other_user = random.choice([u for u in users if u["vpa"] != user["vpa"]])
            receiver_vpa = other_user["vpa"]
            is_new_recipient = 1 if random.random() < 0.2 else 0
            receiver_risk_flag = 0

        device_changed = 1 if random.random() < 0.03 else 0
        location_changed = 1 if random.random() < 0.04 else 0
        device_id = f"DEV_{uuid.uuid4().hex[:8].upper()}" if device_changed else user["primary_device"]
        city = random.choice([c for c in CITIES if c != user["primary_city"]]) if location_changed else user["primary_city"]

        # Velocity metrics for normal user
        txn_velocity_10m = np.random.poisson(lam=0.15)
        txn_velocity_1h = txn_velocity_10m + np.random.poisson(lam=0.4)

        amount_to_avg_ratio = round(amount / user["avg_amount"], 3)

        records.append({
            "timestamp": txn_time.isoformat(),
            "sender_vpa": user["vpa"],
            "receiver_vpa": receiver_vpa,
            "amount": amount,
            "channel": channel,
            "hour_of_day": hour,
            "day_of_week": txn_time.weekday(),
            "is_weekend": 1 if txn_time.weekday() >= 5 else 0,
            "device_changed": device_changed,
            "location_changed": location_changed,
            "sender_avg_amount_30d": user["avg_amount"],
            "amount_to_avg_ratio": amount_to_avg_ratio,
            "txn_velocity_10m": txn_velocity_10m,
            "txn_velocity_1h": txn_velocity_1h,
            "is_new_recipient": is_new_recipient,
            "receiver_risk_flag": receiver_risk_flag,
            "account_age_days": user["account_age_days"],
            "is_fraud": 0,
            "fraud_scenario": "NORMAL"
        })

    # 2. Injected Realistic Fraud Scenarios
    fraud_types = ["ACCOUNT_TAKEOVER", "PHISHING_QR", "VELOCITY_BURST", "HIGH_VALUE_NIGHT_DRAIN", "MULE_FUNNEL"]
    for _ in range(target_fraud_count):
        user = random.choice(users)
        scenario = random.choice(fraud_types)
        
        day_offset = random.randint(0, 15)
        channel = "P2P"
        device_changed = 0
        location_changed = 0
        is_new_recipient = 1
        receiver_risk_flag = 1 if random.random() < 0.4 else 0
        receiver_vpa = f"suspicious_mule_{random.randint(100, 999)}@{random.choice(COMMON_BANKS)}"

        if scenario == "ACCOUNT_TAKEOVER":
            # Attacker logged in from new device & distant city, attempting to drain balance
            hour = random.choice([1, 2, 3, 4, 5, 23])
            device_changed = 1
            location_changed = 1
            amount = round(random.uniform(40000.0, 100000.0), 2)
            txn_velocity_10m = random.randint(1, 3)
            txn_velocity_1h = txn_velocity_10m + random.randint(1, 4)
            channel = "P2P"

        elif scenario == "PHISHING_QR":
            # User duped into scanning fake QR code claiming to "receive money"
            hour = random.choice(range(9, 21))
            channel = "QR_CODE"
            device_changed = 0
            location_changed = 0
            amount = round(random.choice([9999.0, 19999.0, 24999.0, 49999.0]), 2)
            txn_velocity_10m = 1
            txn_velocity_1h = 1
            receiver_risk_flag = 1

        elif scenario == "VELOCITY_BURST":
            # High-speed script draining funds in rapid increments
            hour = random.choice(range(24))
            device_changed = random.choice([0, 1])
            location_changed = 0
            amount = round(random.uniform(5000.0, 25000.0), 2)
            txn_velocity_10m = random.randint(4, 9)
            txn_velocity_1h = txn_velocity_10m + random.randint(2, 6)
            channel = random.choice(["P2P", "COLLECT_REQUEST"])

        elif scenario == "HIGH_VALUE_NIGHT_DRAIN":
            # Odd hours, massive ratio to average amount
            hour = random.choice([1, 2, 3, 4])
            device_changed = random.choice([0, 1])
            location_changed = random.choice([0, 1])
            amount = round(random.uniform(60000.0, 100000.0), 2)
            txn_velocity_10m = random.randint(1, 3)
            txn_velocity_1h = txn_velocity_10m + random.randint(1, 3)
            channel = "P2P"

        else: # MULE_FUNNEL
            hour = random.choice(range(10, 22))
            channel = "P2P"
            device_changed = 0
            location_changed = 0
            amount = round(random.uniform(15000.0, 45000.0), 2)
            txn_velocity_10m = random.randint(2, 5)
            txn_velocity_1h = txn_velocity_10m + random.randint(3, 7)
            receiver_risk_flag = 1

        txn_time = base_time + timedelta(days=day_offset, hours=hour, minutes=random.randint(0, 59))
        amount_to_avg_ratio = round(amount / user["avg_amount"], 3)
        fraud_account_age = random.randint(3, 25) if scenario == "MULE_FUNNEL" else user["account_age_days"]

        records.append({
            "timestamp": txn_time.isoformat(),
            "sender_vpa": user["vpa"],
            "receiver_vpa": receiver_vpa,
            "amount": amount,
            "channel": channel,
            "hour_of_day": hour,
            "day_of_week": txn_time.weekday(),
            "is_weekend": 1 if txn_time.weekday() >= 5 else 0,
            "device_changed": device_changed,
            "location_changed": location_changed,
            "sender_avg_amount_30d": user["avg_amount"],
            "amount_to_avg_ratio": amount_to_avg_ratio,
            "txn_velocity_10m": txn_velocity_10m,
            "txn_velocity_1h": txn_velocity_1h,
            "is_new_recipient": is_new_recipient,
            "receiver_risk_flag": receiver_risk_flag,
            "account_age_days": fraud_account_age,
            "is_fraud": 1,
            "fraud_scenario": scenario
        })

    # Sort chronologically by timestamp for realistic time-based evaluation splits
    df = pd.DataFrame(records).sort_values("timestamp").reset_index(drop=True)
    return df


if __name__ == "__main__":
    print("Generating synthetic UPI fraud dataset...")
    data = generate_synthetic_upi_dataset(num_records=5000, fraud_ratio=0.05)
    print(f"Generated {len(data)} records.")
    print("Class distribution:")
    print(data["is_fraud"].value_counts(normalize=True))
    print("Fraud scenarios breakdown:")
    print(data[data['is_fraud'] == 1]["fraud_scenario"].value_counts())
