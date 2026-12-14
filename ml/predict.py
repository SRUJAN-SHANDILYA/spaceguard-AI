"""Shared prediction helpers for the API and batch inference."""
import joblib
import numpy as np
import pandas as pd

def load_bundle(path="ml/models/isolation_forest.joblib"):
    return joblib.load(path)

def predict_records(records, bundle):
    frame = pd.DataFrame(records)
    features = bundle["features"]
    missing = [c for c in features if c not in frame]
    if missing:
        raise ValueError("Missing feature(s): " + ", ".join(missing))
    x = frame[features].astype(float)
    scores = -bundle["model"].decision_function(x)
    threshold = bundle["threshold"]
    return [{"anomaly_score": float(s), "is_anomaly": bool(s >= threshold),
             "severity": "HIGH" if s >= threshold * 1.35 else
                         "ELEVATED" if s >= threshold else "NORMAL"}
            for s in scores]
