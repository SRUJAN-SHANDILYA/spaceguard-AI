"""Train Isolation Forest and evaluate it against a transparent rule baseline.

Threshold selection is performed on a validation split; the test split is
held back for final reporting. Inputs are synthetic demonstration data.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "altitude_km", "speed_kms", "along_track_error_km",
    "cross_track_error_km", "attitude_rate_dps", "bus_power_deviation_pct",
    "signal_to_noise_db", "packet_loss_pct", "temperature_c",
]


def rule_baseline(df: pd.DataFrame) -> np.ndarray:
    """Simple transparent baseline; not the dashboard's full 17-rule engine."""
    return (
        (df.along_track_error_km.abs() > 0.45)
        | (df.cross_track_error_km.abs() > 0.35)
        | (df.attitude_rate_dps > 0.13)
        | (df.bus_power_deviation_pct.abs() > 10)
        | (df.signal_to_noise_db < 12)
        | (df.packet_loss_pct > 12)
    ).astype(int).to_numpy()


def metrics(y_true, y_pred, scores=None):
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0
    )
    result = {
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }
    if scores is not None:
        result["roc_auc"] = float(roc_auc_score(y_true, scores))
        result["average_precision"] = float(average_precision_score(y_true, scores))
    return result


def choose_threshold(y_true, scores) -> float:
    # Tune the operating point on validation data only.
    candidates = np.unique(np.quantile(scores, np.linspace(0.80, 0.995, 100)))
    if len(candidates) == 0:
        raise ValueError("Could not derive anomaly-score thresholds")
    return float(max(
        candidates,
        key=lambda threshold: metrics(y_true, (scores >= threshold).astype(int))["f1"],
    ))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="ml/data/telemetry.csv")
    parser.add_argument("--model", default="ml/models/isolation_forest.joblib")
    parser.add_argument("--metrics", default="ml/reports/metrics.json")
    args = parser.parse_args()

    df = pd.read_csv(args.data).dropna(subset=FEATURES + ["is_anomaly"])
    if df.empty or df.is_anomaly.nunique() < 2:
        raise ValueError("Dataset must contain both normal and anomalous labelled rows")

    X = df[FEATURES].astype(float)
    y = df.is_anomaly.astype(int)

    # 60% train, 20% validation, 20% untouched final test.
    X_train, X_holdout, y_train, y_holdout = train_test_split(
        X, y, test_size=0.40, random_state=42, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_holdout, y_holdout, test_size=0.50, random_state=43, stratify=y_holdout
    )

    # Isolation Forest is fitted only on nominal training observations.
    model = make_pipeline(
        StandardScaler(),
        IsolationForest(
            n_estimators=300, contamination="auto",
            max_samples="auto", random_state=42, n_jobs=-1,
        ),
    )
    model.fit(X_train.loc[y_train == 0])

    validation_scores = -model.decision_function(X_val)
    threshold = choose_threshold(y_val, validation_scores)

    test_scores = -model.decision_function(X_test)
    ml_predictions = (test_scores >= threshold).astype(int)
    baseline_predictions = rule_baseline(df.loc[X_test.index])

    report = {
        "disclaimer": (
            "Synthetic-data benchmark only; not operational satellite telemetry "
            "or a validated space-safety model."
        ),
        "rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "validation_rows": int(len(X_val)),
        "test_rows": int(len(X_test)),
        "anomaly_fraction": float(y.mean()),
        "threshold": threshold,
        "isolation_forest": metrics(y_test, ml_predictions, test_scores),
        "rule_baseline": metrics(y_test, baseline_predictions),
        "classification_report": classification_report(
            y_test, ml_predictions, output_dict=True, zero_division=0
        ),
    }

    model_path, metrics_path = Path(args.model), Path(args.metrics)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEATURES, "threshold": threshold}, model_path)
    metrics_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
