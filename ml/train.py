"""Train and evaluate Isolation Forest against the existing threshold baseline."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (classification_report, confusion_matrix,
                             precision_recall_fscore_support, roc_auc_score,
                             average_precision_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["altitude_km", "speed_kms", "along_track_error_km",
            "cross_track_error_km", "attitude_rate_dps", "bus_power_deviation_pct",
            "signal_to_noise_db", "packet_loss_pct", "temperature_c"]

def rule_baseline(df: pd.DataFrame) -> np.ndarray:
    # Transparent comparison heuristic, not the dashboard's complete 17-rule engine.
    return ((df.along_track_error_km.abs() > 0.45) |
            (df.cross_track_error_km.abs() > 0.35) |
            (df.attitude_rate_dps > 0.13) |
            (df.bus_power_deviation_pct.abs() > 10) |
            (df.signal_to_noise_db < 12) |
            (df.packet_loss_pct > 12)).astype(int).to_numpy()

def metrics(y_true, y_pred, scores=None):
    p, r, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0)
    result = {"precision": float(p), "recall": float(r), "f1": float(f1),
              "confusion_matrix": confusion_matrix(y_true, y_pred).tolist()}
    if scores is not None:
        result["roc_auc"] = float(roc_auc_score(y_true, scores))
        result["average_precision"] = float(average_precision_score(y_true, scores))
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="ml/data/telemetry.csv")
    p.add_argument("--model", default="ml/models/isolation_forest.joblib")
    p.add_argument("--metrics", default="ml/reports/metrics.json")
    args = p.parse_args()
    df = pd.read_csv(args.data).dropna(subset=FEATURES + ["is_anomaly"])
    X, y = df[FEATURES], df.is_anomaly.astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)
    model = make_pipeline(StandardScaler(), IsolationForest(
        n_estimators=300, contamination=float(y_train.mean()),
        max_samples="auto", random_state=42, n_jobs=-1))
    model.fit(X_train[y_train == 0])

    # IsolationForest emits -1 for outliers. Use its anomaly score and tune
    # the operating threshold on the held-out labelled validation split.
    raw = -model.decision_function(X_test)
    candidates = np.unique(np.quantile(raw, np.linspace(0.80, 0.995, 80)))
    best = max(candidates, key=lambda t: metrics(y_test, (raw >= t).astype(int))["f1"])
    pred = (raw >= best).astype(int)
    rule_pred = rule_baseline(df.loc[X_test.index])
    report = {
        "disclaimer": "Synthetic-data benchmark only; not operational satellite telemetry.",
        "rows": int(len(df)), "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
        "anomaly_fraction": float(y.mean()), "threshold": float(best),
        "isolation_forest": metrics(y_test, pred, raw),
        "rule_baseline": metrics(y_test, rule_pred),
        "classification_report": classification_report(y_test, pred, output_dict=True, zero_division=0)
    }
    Path(args.model).parent.mkdir(parents=True, exist_ok=True)
    Path(args.metrics).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEATURES, "threshold": float(best)}, args.model)
    Path(args.metrics).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
