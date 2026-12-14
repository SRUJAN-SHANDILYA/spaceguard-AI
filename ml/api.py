"""FastAPI inference endpoint for the SpaceGuard dashboard."""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from predict import load_bundle, predict_records

app = FastAPI(title="SpaceGuard ML anomaly service", version="1.0.0")
BUNDLE_PATH = Path(__file__).parent / "models" / "isolation_forest.joblib"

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

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": BUNDLE_PATH.exists(),
            "data_scope": "synthetic demonstration data"}

@app.post("/predict")
def predict(batch: list[Telemetry]):
    if not BUNDLE_PATH.exists():
        raise HTTPException(503, "Model not trained. Run python ml/train.py first.")
    try:
        return {"predictions": predict_records([x.model_dump() for x in batch],
                                                load_bundle(str(BUNDLE_PATH)))}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
