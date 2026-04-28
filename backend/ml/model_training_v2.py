"""
NeuroVoice ML Training Pipeline v2
===================================
Trains Random Forest, SVM, and XGBoost on the UCI Parkinson's dataset.
Performs 5-fold stratified cross-validation, evaluates on a held-out test set,
and saves the best model along with scaler and training report.
"""

import os
import sys
import json
import warnings
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report,
)
import joblib

warnings.filterwarnings("ignore")

# ── Feature configuration ────────────────────────────────────────────────
# These 16 columns match what the audio feature extractor produces.
FEATURE_COLUMNS = [
    "MDVP:Fo(Hz)", "MDVP:Fhi(Hz)", "MDVP:Flo(Hz)",
    "MDVP:Jitter(%)", "MDVP:Jitter(Abs)", "MDVP:RAP", "MDVP:PPQ", "Jitter:DDP",
    "MDVP:Shimmer", "MDVP:Shimmer(dB)", "Shimmer:APQ3", "Shimmer:APQ5",
    "MDVP:APQ", "Shimmer:DDA",
    "NHR", "HNR",
]

# Friendly names for the UI / reports
FEATURE_FRIENDLY = [
    "Fundamental Freq (Fo)", "Max Freq (Fhi)", "Min Freq (Flo)",
    "Jitter %", "Jitter Abs", "RAP", "PPQ", "DDP",
    "Shimmer %", "Shimmer dB", "APQ3", "APQ5", "APQ", "DDA",
    "NHR", "HNR",
]

TARGET_COLUMN = "status"
DROP_COLUMNS = ["name", "RPDE", "DFA", "spread1", "spread2", "D2", "PPE"]


# ── Helpers ───────────────────────────────────────────────────────────────
def load_and_preprocess(data_path: str):
    """Load UCI Parkinson's CSV and return (X, y) numpy arrays."""
    df = pd.read_csv(data_path)
    df.columns = [c.strip() for c in df.columns]

    cols_to_drop = [c for c in DROP_COLUMNS if c in df.columns]
    df = df.drop(columns=cols_to_drop)

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Target column '{TARGET_COLUMN}' not found. Columns: {list(df.columns)}")

    missing = [c for c in FEATURE_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")

    X = df[FEATURE_COLUMNS].values.astype(np.float64)
    y = df[TARGET_COLUMN].values.astype(np.int32)

    X = np.nan_to_num(X, nan=0.0, posinf=1e10, neginf=-1e10)
    return X, y


def evaluate_model(model, X_test, y_test) -> dict:
    """Return a metrics dictionary for a fitted model."""
    y_pred = model.predict(X_test)

    if hasattr(model, "predict_proba"):
        y_proba = model.predict_proba(X_test)[:, 1]
    else:
        y_proba = y_pred.astype(float)

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }


# ── Main training ─────────────────────────────────────────────────────────
def train():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "..", "data", "parkinsons.data")
    output_dir = os.path.join(base_dir, "..", "artifacts")
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 60)
    print("  NeuroVoice ML Training Pipeline v2")
    print("=" * 60)

    # 1. Load ────────────────────────────────────────────────────────────
    X, y = load_and_preprocess(data_path)
    print(f"\nDataset  : {X.shape[0]} samples, {X.shape[1]} features")
    print(f"Classes  : Healthy={int(np.sum(y == 0))}, Parkinson's={int(np.sum(y == 1))}")

    # 2. Stratified train / test split ───────────────────────────────────
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )
    print(f"Split    : Train={len(X_train)}, Test={len(X_test)}")

    # 3. Scale ───────────────────────────────────────────────────────────
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    # 4. Models ──────────────────────────────────────────────────────────
    pos_weight = float(np.sum(y == 0)) / float(np.sum(y == 1))
    models = {
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=10, min_samples_split=5,
            random_state=42, class_weight="balanced",
        ),
        "SVM": SVC(
            kernel="rbf", C=10, gamma="scale",
            probability=True, random_state=42, class_weight="balanced",
        ),
        "XGBoost": XGBClassifier(
            n_estimators=200, max_depth=5, learning_rate=0.1,
            use_label_encoder=False, eval_metric="logloss",
            random_state=42, scale_pos_weight=pos_weight,
        ),
    }

    # 5. Cross-validation + evaluation ───────────────────────────────────
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    best_model = None
    best_auc = 0.0
    best_name = ""

    print("\n" + "-" * 60)
    for name, model in models.items():
        print(f"\n>>> {name}")
        cv_scores = cross_val_score(model, X_train_s, y_train, cv=cv, scoring="roc_auc")
        print(f"    CV ROC-AUC : {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

        model.fit(X_train_s, y_train)
        metrics = evaluate_model(model, X_test_s, y_test)
        metrics["cv_roc_auc_mean"] = round(float(cv_scores.mean()), 4)
        metrics["cv_roc_auc_std"] = round(float(cv_scores.std()), 4)
        results[name] = metrics

        print(f"    Accuracy   : {metrics['accuracy']}")
        print(f"    Precision  : {metrics['precision']}")
        print(f"    Recall     : {metrics['recall']}")
        print(f"    F1-Score   : {metrics['f1_score']}")
        print(f"    ROC-AUC    : {metrics['roc_auc']}")

        if metrics["roc_auc"] > best_auc:
            best_auc = metrics["roc_auc"]
            best_model = model
            best_name = name

    # 6. Save artifacts ──────────────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print(f"  Best Model: {best_name}  (ROC-AUC: {best_auc})")
    print(f"{'=' * 60}")

    joblib.dump(best_model, os.path.join(output_dir, "model.joblib"))
    joblib.dump(scaler, os.path.join(output_dir, "scaler.joblib"))

    with open(os.path.join(output_dir, "feature_names.json"), "w") as f:
        json.dump({"columns": FEATURE_COLUMNS, "friendly": FEATURE_FRIENDLY}, f, indent=2)

    report = {
        "best_model": best_name,
        "feature_count": len(FEATURE_COLUMNS),
        "feature_names": FEATURE_COLUMNS,
        "dataset_samples": int(X.shape[0]),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "results": results,
    }
    with open(os.path.join(output_dir, "training_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nArtifacts saved to {output_dir}/")
    return best_model, scaler, results


if __name__ == "__main__":
    train()
