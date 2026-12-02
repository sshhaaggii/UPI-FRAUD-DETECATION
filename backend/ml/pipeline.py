"""
ML Feature Preprocessing & Model Pipeline Architectures for UPI Transaction Fraud Detection.
Includes:
- Baseline 1: Standardized ColumnTransformer
- Model 1: Logistic Regression Pipeline (interpretable linear log-odds)
- Model 2: Tree-Based Gradient Boosting Pipeline (non-linear interaction modeling)
"""

from typing import List, Dict, Any, Tuple
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline

try:
    from ml.features import NUMERICAL_FEATURES, CATEGORICAL_FEATURES, ALL_MODEL_FEATURES
except ImportError:
    from features import NUMERICAL_FEATURES, CATEGORICAL_FEATURES, ALL_MODEL_FEATURES


def build_preprocessor() -> ColumnTransformer:
    """
    Constructs a ColumnTransformer that scales numerical signals and one-hot encodes categorical channels.
    """
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERICAL_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES)
        ],
        remainder="drop"
    )


def build_logistic_regression_pipeline() -> Pipeline:
    """
    Constructs the interpretable Logistic Regression classification pipeline.
    Uses balanced class weighting and L2 regularization to handle high class imbalance.
    """
    preprocessor = build_preprocessor()
    classifier = LogisticRegression(
        class_weight="balanced",
        max_iter=1000,
        C=1.0,
        solver="lbfgs",
        random_state=42
    )
    return Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])


def build_tree_classifier_pipeline() -> Pipeline:
    """
    Constructs the tree-based HistGradientBoostingClassifier pipeline.
    Captures non-linear thresholds and high-order interaction effects.
    """
    preprocessor = build_preprocessor()
    classifier = HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.08,
        max_depth=6,
        min_samples_leaf=20,
        class_weight="balanced",
        random_state=42
    )
    return Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])


def build_fraud_detection_pipeline() -> Pipeline:
    """
    Default production pipeline alias (HistGradientBoostingClassifier).
    """
    return build_tree_classifier_pipeline()


def get_transformed_feature_names(fitted_pipeline: Pipeline) -> List[str]:
    """
    Retrieves the exact list of transformed feature names after ColumnTransformer preprocessing.
    """
    preprocessor = fitted_pipeline.named_steps["preprocessor"]
    names = []
    # Numerical names
    names.extend(NUMERICAL_FEATURES)
    # One-hot encoded categorical names
    cat_encoder = preprocessor.named_transformers_["cat"]
    if hasattr(cat_encoder, "get_feature_names_out"):
        cat_names = list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES))
        names.extend(cat_names)
    else:
        names.extend([f"channel_{c}" for c in ["COLLECT_REQUEST", "P2M", "P2P", "QR_CODE"]])
    return names
