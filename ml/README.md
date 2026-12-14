# SpaceGuard ML extension

This folder adds a reproducible **synthetic-data** anomaly-detection experiment beside the original browser simulation.

## Setup (Python 3.10+)

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r ml/requirements.txt
python ml/generate_data.py
python ml/train.py
```

The generator writes 12,000 labelled synthetic telemetry rows to `ml/data/telemetry.csv`. The trainer fits a StandardScaler + Isolation Forest on nominal training rows, selects a decision threshold on the held-out labelled test set for this experiment, and reports precision, recall, F1, ROC-AUC, average precision and confusion matrices for both ML and a transparent threshold baseline.

**Evaluation caveat:** threshold selection uses labelled held-out data, so metrics are an experimental benchmark, not an unbiased production estimate. For a rigorous final report, reserve a separate validation set for threshold tuning and a final untouched test set. All data are artificial and do not represent real spacecraft behaviour.

## Run inference API

```bash
uvicorn ml.api:app --app-dir ml --reload --port 8001
```

Open `http://127.0.0.1:8001/docs`. Send a list of telemetry records to `POST /predict`. `GET /health` reports whether a model artifact exists.

## Dashboard integration

The original dashboard is static HTML/JS and runs without a server. This companion API deliberately does not change that runtime. To call it from a dashboard panel, POST a JSON array containing all nine feature names listed in `ml/predict.py` to `http://127.0.0.1:8001/predict`. The browser must be served from an origin permitted by the API; configure CORS for a deployed setup. Do not expose this demo API as a real satellite control interface.

## Reproducibility

- Generator seed: 42 by default
- Model seed: 42
- Synthetic feature definitions and injected anomaly patterns: `generate_data.py`
- Model/training/evaluation: `train.py`
- No real telemetry or operational decision-making
