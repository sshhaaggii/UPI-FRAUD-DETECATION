"""
Model Training & Comparative Benchmark Script for UPI Fraud Detection.
Trains and compares:
1. Heuristic Rules Baseline
2. Logistic Regression (interpretable linear log-odds)
3. Tree-based Classifier (HistGradientBoostingClassifier)

Only uses pre-authorization transaction-time features.
Serializes artifacts, feature coefficients, and comparison benchmarks.
"""

import os
import time
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    brier_score_loss,
    log_loss
)

try:
    from ml.features import (
        ALL_MODEL_FEATURES,
        NUMERICAL_FEATURES,
        CATEGORICAL_FEATURES,
        FEATURE_MANIFEST_VERSION,
        get_feature_manifest
    )
    from ml.dataset_generator import generate_synthetic_upi_dataset
    from ml.pipeline import (
        build_logistic_regression_pipeline,
        build_tree_classifier_pipeline,
        get_transformed_feature_names
    )
    from ml.rules_baseline import RulesBaselineScorer
except ImportError:
    from features import (
        ALL_MODEL_FEATURES,
        NUMERICAL_FEATURES,
        CATEGORICAL_FEATURES,
        FEATURE_MANIFEST_VERSION,
        get_feature_manifest
    )
    from dataset_generator import generate_synthetic_upi_dataset
    from pipeline import (
        build_logistic_regression_pipeline,
        build_tree_classifier_pipeline,
        get_transformed_feature_names
    )
    from rules_baseline import RulesBaselineScorer


def evaluate_model_performance(name: str, y_true: np.ndarray, y_proba: np.ndarray, threshold: float = 0.40) -> dict:
    """
    Computes standard classification benchmark metrics on held-out test data.
    """
    y_pred = (y_proba >= threshold).astype(int)
    roc_auc = float(roc_auc_score(y_true, y_proba))
    pr_auc = float(average_precision_score(y_true, y_proba))
    brier = float(brier_score_loss(y_true, y_proba))
    cm = confusion_matrix(y_true, y_pred).tolist()
    report = classification_report(y_true, y_pred, output_dict=True, zero_division=0)

    return {
        "model_name": name,
        "threshold": threshold,
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "brier_score": round(brier, 4),
        "recall": round(report["1"]["recall"], 4),
        "precision": round(report["1"]["precision"], 4),
        "f1_score": round(report["1"]["f1-score"], 4),
        "confusion_matrix": cm,
        "classification_report": report
    }


def train_and_evaluate_model():
    base_dir = Path(__file__).resolve().parent
    models_dir = base_dir / "saved_models"
    models_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("UPI FRAUD RISK-SCORING: COMPARATIVE TRAINING & BENCHMARK WORKFLOW")
    print("=" * 70)

    # 1. Generate Synthetic Training Data (Pre-authorization features only)
    print("\n[Step 1/6] Generating synthetic dataset (30,000 transactions, 4.5% fraud)...")
    df = generate_synthetic_upi_dataset(num_records=30000, fraud_ratio=0.045, random_seed=42)

    X = df[ALL_MODEL_FEATURES]
    y = df["is_fraud"]

    print(f"Total records: {len(df):,} | Fraud records: {y.sum():,} ({y.mean() * 100:.2f}%)")

    # 2. Time-Based Train / Test Split
    print("\n[Step 2/6] Performing 80/20 chronological time-based train/test split...")
    df = df.sort_values("timestamp").reset_index(drop=True)
    split_idx = int(len(df) * 0.80)
    df_train = df.iloc[:split_idx].reset_index(drop=True)
    df_test = df.iloc[split_idx:].reset_index(drop=True)

    X_train = df_train[ALL_MODEL_FEATURES]
    y_train = df_train["is_fraud"]
    X_test = df_test[ALL_MODEL_FEATURES]
    y_test = df_test["is_fraud"]

    training_window = {
        "start": str(df_train["timestamp"].min()),
        "end": str(df_train["timestamp"].max()),
        "total_records": len(df_train),
        "fraud_count": int(y_train.sum()),
        "fraud_ratio": round(float(y_train.mean()), 4)
    }
    evaluation_window = {
        "start": str(df_test["timestamp"].min()),
        "end": str(df_test["timestamp"].max()),
        "total_records": len(df_test),
        "fraud_count": int(y_test.sum()),
        "fraud_ratio": round(float(y_test.mean()), 4)
    }

    feature_baselines = {}
    for col in NUMERICAL_FEATURES:
        feature_baselines[col] = {
            "mean": round(float(df_train[col].mean()), 4),
            "std": round(float(df_train[col].std() or 1.0), 4),
            "median": round(float(df_train[col].median()), 4),
            "p5": round(float(df_train[col].quantile(0.05)), 4),
            "p95": round(float(df_train[col].quantile(0.95)), 4)
        }

    print(f"Train window: {training_window['start']} -> {training_window['end']} ({len(X_train):,} samples, {y_train.mean()*100:.2f}% fraud)")
    print(f"Eval window:  {evaluation_window['start']} -> {evaluation_window['end']} ({len(X_test):,} samples, {y_test.mean()*100:.2f}% fraud)")

    # 3. Model 1: Deterministic Rules Baseline
    print("\n[Step 3/6] Evaluating Heuristic Rules Baseline...")
    rules_baseline = RulesBaselineScorer(decision_threshold=0.40)
    t0 = time.perf_counter()
    y_proba_rules = rules_baseline.predict_proba(X_test)[:, 1]
    latency_rules = (time.perf_counter() - t0) / len(X_test) * 1000.0

    rules_metrics = evaluate_model_performance("Rules Baseline (Deterministic Heuristics)", y_test.values, y_proba_rules)
    rules_metrics["latency_ms_per_txn"] = round(latency_rules, 3)

    # 4. Model 2: Logistic Regression (Interpretable Linear Model)
    print("\n[Step 4/6] Training Logistic Regression Pipeline (v1.0.0-logistic)...")
    pipe_logistic = build_logistic_regression_pipeline()
    pipe_logistic.fit(X_train, y_train)

    t0 = time.perf_counter()
    y_proba_logistic = pipe_logistic.predict_proba(X_test)[:, 1]
    latency_logistic = (time.perf_counter() - t0) / len(X_test) * 1000.0

    logistic_metrics = evaluate_model_performance("Logistic Regression (v1.0.0-logistic)", y_test.values, y_proba_logistic)
    logistic_metrics["latency_ms_per_txn"] = round(latency_logistic, 3)

    # Extract logistic regression coefficients & feature scales
    transformed_feature_names = get_transformed_feature_names(pipe_logistic)
    classifier_lr = pipe_logistic.named_steps["classifier"]
    preprocessor = pipe_logistic.named_steps["preprocessor"]
    scaler = preprocessor.named_transformers_["num"]

    coefficients = {
        name: float(weight)
        for name, weight in zip(transformed_feature_names, classifier_lr.coef_[0])
    }
    odds_ratios = {name: round(float(np.exp(w)), 4) for name, w in coefficients.items()}

    scaler_mean = {name: float(m) for name, m in zip(NUMERICAL_FEATURES, scaler.mean_)}
    scaler_scale = {name: float(s) for name, s in zip(NUMERICAL_FEATURES, scaler.scale_)}

    logistic_meta = {
        "model_version": "v1.0.0-logistic",
        "intercept": float(classifier_lr.intercept_[0]),
        "coefficients": coefficients,
        "odds_ratios": odds_ratios,
        "scaler_mean": scaler_mean,
        "scaler_scale": scaler_scale,
        "features": transformed_feature_names
    }

    # 5. Model 3: Tree-Based Classifier (HistGradientBoostingClassifier)
    print("\n[Step 5/6] Training Tree-Based Classifier (v1.0.0-hgbc)...")
    pipe_tree = build_tree_classifier_pipeline()
    pipe_tree.fit(X_train, y_train)

    t0 = time.perf_counter()
    y_proba_tree = pipe_tree.predict_proba(X_test)[:, 1]
    latency_tree = (time.perf_counter() - t0) / len(X_test) * 1000.0

    tree_metrics = evaluate_model_performance("HistGradientBoostingClassifier (v1.0.0-hgbc)", y_test.values, y_proba_tree)
    tree_metrics["latency_ms_per_txn"] = round(latency_tree, 3)

    # 6. Save Artifacts & Comparison Table
    print("\n[Step 6/6] Serializing model artifacts and benchmarks...")

    # Save model files
    path_logistic = models_dir / "model_logistic_v1.joblib"
    path_tree = models_dir / "model_tree_v1.joblib"
    path_active = models_dir / "upi_fraud_model.joblib"

    joblib.dump(pipe_logistic, path_logistic)
    joblib.dump(pipe_tree, path_tree)
    joblib.dump(pipe_tree, path_active) # Default production model

    # Save logistic coefficients
    path_lr_meta = models_dir / "logistic_coefficients.json"
    with open(path_lr_meta, "w") as f:
        json.dump(logistic_meta, f, indent=2)

    # Save feature manifest
    manifest = get_feature_manifest()
    path_manifest = models_dir / "feature_manifest_v1.json"
    with open(path_manifest, "w") as f:
        json.dump(manifest, f, indent=2)

    # Save feature baseline reference distributions for drift tracking
    path_baselines = models_dir / "feature_baselines.json"
    with open(path_baselines, "w") as f:
        json.dump(feature_baselines, f, indent=2)

    # Comparison Table
    comparison = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_size": len(df),
        "test_size": len(X_test),
        "fraud_ratio": 0.045,
        "feature_manifest_version": FEATURE_MANIFEST_VERSION,
        "training_window": training_window,
        "evaluation_window": evaluation_window,
        "offline_validation_label_status": "LABELED_EVALUATION_SET",
        "live_monitoring_label_status": "PENDING_SETTLEMENT_LABELS",
        "models": [
            rules_metrics,
            logistic_metrics,
            tree_metrics
        ],
        "active_production_model": "v1.0.0-hgbc",
        "baseline_model": "v1.0.0-logistic"
    }

    path_comparison = models_dir / "model_comparison.json"
    with open(path_comparison, "w") as f:
        json.dump(comparison, f, indent=2)

    path_metrics = models_dir / "model_metrics.json"
    metrics_payload = {
        "model_name": "HistGradientBoostingClassifier + ColumnTransformer",
        "version_tag": "v1.0.0-hgbc",
        "feature_version": FEATURE_MANIFEST_VERSION,
        "threshold": 0.40,
        "roc_auc": tree_metrics["roc_auc"],
        "pr_auc": tree_metrics["pr_auc"],
        "confusion_matrix": tree_metrics["confusion_matrix"],
        "classification_report": tree_metrics["classification_report"],
        "training_window": training_window,
        "evaluation_window": evaluation_window,
        "offline_validation_label_status": "LABELED_EVALUATION_SET",
        "live_monitoring_label_status": "PENDING_SETTLEMENT_LABELS",
        "features": ALL_MODEL_FEATURES,
        "total_trained_records": len(df),
        "fraud_ratio": 0.045
    }
    with open(path_metrics, "w") as f:
        json.dump(metrics_payload, f, indent=2)

    # Print Summary Table
    print("\n" + "=" * 80)
    print(f"{'Model Architecture':<36} | {'ROC-AUC':<8} | {'PR-AUC':<8} | {'Recall':<8} | {'Precision':<9} | {'F1':<6}")
    print("-" * 80)
    for m in comparison["models"]:
        print(f"{m['model_name']:<36} | {m['roc_auc']:<8.4f} | {m['pr_auc']:<8.4f} | {m['recall']:<8.4f} | {m['precision']:<9.4f} | {m['f1_score']:<6.4f}")
    print("=" * 80)

    # Top Logistic Regression Risk Weights
    print("\nTop Logistic Regression Feature Drivers (Positive Log-Odds):")
    sorted_weights = sorted(coefficients.items(), key=lambda x: x[1], reverse=True)
    for feat, w in sorted_weights[:6]:
        print(f"  • {feat:<24} Weight: {w:+.4f} | Odds Ratio: {np.exp(w):.2f}x")

    # Update Database ModelVersion records if available
    try:
        from app.db.session import SessionLocal
        from app.models.model_version import ModelVersion
        from datetime import datetime, timezone

        db = SessionLocal()
        try:
            # 1. Logistic Regression ModelVersion
            lr_record = db.query(ModelVersion).filter(ModelVersion.version_tag == "v1.0.0-logistic").first()
            if not lr_record:
                lr_record = ModelVersion(
                    version_tag="v1.0.0-logistic",
                    algorithm_name="LogisticRegression(class_weight='balanced', C=1.0)",
                    description="Linear interpretable model providing log-odds feature attribution",
                    training_dataset_size=len(df),
                    fraud_ratio=0.045,
                    metrics=logistic_metrics,
                    hyperparameters={"C": 1.0, "penalty": "l2", "solver": "lbfgs", "class_weight": "balanced"},
                    feature_list=ALL_MODEL_FEATURES,
                    artifact_path=str(path_logistic),
                    is_active=False,
                    created_at=datetime.now(timezone.utc)
                )
                db.add(lr_record)
            else:
                lr_record.metrics = logistic_metrics

            # 2. Tree-based ModelVersion
            tree_record = db.query(ModelVersion).filter(ModelVersion.version_tag == "v1.0.0-hgbc").first()
            if not tree_record:
                tree_record = ModelVersion(
                    version_tag="v1.0.0-hgbc",
                    algorithm_name="HistGradientBoostingClassifier + ColumnTransformer",
                    description="Non-linear tree ensemble capturing complex fraud interaction effects",
                    training_dataset_size=len(df),
                    fraud_ratio=0.045,
                    metrics=tree_metrics,
                    hyperparameters={"max_iter": 150, "learning_rate": 0.08, "max_depth": 6, "class_weight": "balanced"},
                    feature_list=ALL_MODEL_FEATURES,
                    artifact_path=str(path_tree),
                    is_active=True,
                    created_at=datetime.now(timezone.utc)
                )
                db.add(tree_record)
            else:
                tree_record.metrics = tree_metrics
                tree_record.is_active = True

            db.commit()
            print("Successfully registered model versions in database!")
        finally:
            db.close()
    except Exception as db_err:
        print(f"Note: Database model version registration skipped ({db_err}).")

    print("\nModel training & comparative evaluation pipeline finished successfully!\n")
    return comparison


if __name__ == "__main__":
    train_and_evaluate_model()
