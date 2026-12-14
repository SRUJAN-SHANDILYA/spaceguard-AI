"""Shared prediction helpers for the API and batch inference."""
import joblib
import pandas as pd


def load_bundle(path="ml/models/isolation_forest.joblib"):
    return joblib.load(path)


def predict_records(records, bundle):
    frame = pd.DataFrame(records)
    features = bundle["features"]
    missing = [column for column in features if column not in frame]
    if missing:
        raise ValueError("Missing feature(s): " + ", ".join(missing))

    values = frame[features].astype(float)
    if values.isnull().any().any():
        raise ValueError("Telemetry values must not contain nulls")
    scores = -bundle["model"].decision_function(values)
    threshold = float(bundle["threshold"])
    output = []
    for score in scores:
        margin = float(score - threshold)
        scale = max(abs(threshold), 1e-6)
        severity = "HIGH" if margin >= 0.5 * scale else (
            "ELEVATED" if margin >= 0 else "NORMAL"
        )
        output.append({
            "anomaly_score": float(score),
            "threshold": threshold,
            "score_margin": margin,
            "is_anomaly": bool(margin >= 0),
            "severity": severity,
        })
    return output
