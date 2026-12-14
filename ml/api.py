"""FastAPI inference service for the SpaceGuard ML demonstration."""
from functools import lru_cache
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from .predict import load_bundle, predict_records
except ImportError:  # Support running the module directly from the ml/ directory.
    from predict import load_bundle, predict_records

ROOT = Path(__file__).parent
BUNDLE_PATH = ROOT / "models" / "isolation_forest.joblib"
METRICS_PATH = ROOT / "reports" / "metrics.json"

app = FastAPI(title="SpaceGuard ML anomaly service", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000", "http://localhost:8000",
        "http://127.0.0.1:5500", "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class Telemetry(BaseModel):
    altitude_km: float
    speed_kms: float
    along_track_error_km: float
    cross_track_error_km: float
    attitude_rate_dps: float
    bus_power_deviation_pct: float
    signal_to_noise_db: float
    packet_loss_pct: float
    temperature_c: float


@lru_cache(maxsize=1)
def model_bundle():
    if not BUNDLE_PATH.exists():
        raise FileNotFoundError("Model not trained. Run python ml/train.py first.")
    return load_bundle(str(BUNDLE_PATH))


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": BUNDLE_PATH.exists(),
        "data_scope": "synthetic demonstration data",
    }


@app.get("/metrics")
def metrics():
    if not METRICS_PATH.exists():
        raise HTTPException(404, "Evaluation report not found. Run python ml/train.py first.")
    return json.loads(METRICS_PATH.read_text())


@app.post("/predict")
def predict(batch: list[Telemetry]):
    if not batch:
        raise HTTPException(422, "Provide at least one telemetry record.")
    try:
        bundle = model_bundle()
        records = [item.model_dump() for item in batch]
        predictions = predict_records(records, bundle)

        # Lightweight rule baseline, included to show agreement/disagreement.
        for record, prediction in zip(records, predictions):
            rule_flag = (
                abs(record["along_track_error_km"]) > 0.45
                or abs(record["cross_track_error_km"]) > 0.35
                or record["attitude_rate_dps"] > 0.13
                or abs(record["bus_power_deviation_pct"]) > 10
                or record["signal_to_noise_db"] < 12
                or record["packet_loss_pct"] > 12
            )
            prediction["rule_based_anomaly"] = bool(rule_flag)
            prediction["detectors_agree"] = bool(
                prediction["is_anomaly"] == rule_flag
            )
        return {"predictions": predictions}
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
