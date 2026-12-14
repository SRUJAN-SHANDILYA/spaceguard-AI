# SpaceGuard ML extension

This folder adds a reproducible **synthetic-data** anomaly-detection experiment and a browser-based ML dashboard alongside the original orbital simulation.

## Setup (Python 3.10+)

Run these commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r ml/requirements.txt
python ml/generate_data.py
python ml/train.py
```

The generator creates 12,000 labelled synthetic telemetry rows in `ml/data/telemetry.csv`. The model is a StandardScaler + Isolation Forest pipeline. It fits on nominal training rows, selects its anomaly-score threshold on a separate validation split, and reports final precision, recall, F1, ROC-AUC, average precision and confusion matrices on an untouched test split. A transparent threshold baseline is evaluated on exactly the same test rows.

**Evaluation caveat:** the synthetic patterns are deliberately injected by the generator, so these metrics measure recovery of those artificial patterns. They are not evidence of real-world satellite fault detection. No real satellite telemetry is used.

## Run the ML dashboard and API

Open two terminals from the repository root (with the virtual environment activated):

Terminal 1 — API:

```bash
uvicorn ml.api:app --app-dir ml --reload --port 8001
```

Terminal 2 — static web server:

```bash
python3 -m http.server 8000
```

Then open `http://127.0.0.1:8000/ml/dashboard.html`. The dashboard checks API health, displays benchmark metrics, and sends entered telemetry to `POST /predict`. The API exposes `GET /health`, `GET /metrics`, and interactive docs at `http://127.0.0.1:8001/docs`.

## Tests

```bash
python -m unittest ml/test_pipeline.py
```

## Telemetry features

All nine fields are required: altitude (km), speed (km/s), along-track and cross-track error (km), attitude rate (degrees/s), bus power deviation (%), signal-to-noise ratio (dB), packet loss (%) and temperature (°C). The page includes a nominal example and an injected-anomaly example to demonstrate inference.

## Limitations

All records are artificial and simplified for software demonstration. The generated values are not an orbital dynamics simulator, not derived from TLEs, and not a validated spacecraft telemetry envelope. The API is a local demo service only; it must not be exposed as a real spacecraft command or collision-avoidance system.
