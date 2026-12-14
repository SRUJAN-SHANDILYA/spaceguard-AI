# SpaceGuard AI

Space domain awareness and orbital threat monitoring: an interactive prototype combining satellite visualisation, orbital collision-risk simulation and decision support.

> **Scope note.** The orbital catalogue and scenarios use simulated data. The original Space Defence Decision Centre uses transparent rule-based anomaly logic. The separate **ML Anomaly Lab** adds a trained Isolation Forest experiment on labelled synthetic telemetry; it is not an operational space-safety or defence system.

## Modules

1. **Orbital Surveillance Explorer** – 3D view of 247 simulated satellites, defunct craft, rocket bodies and debris.
2. **Collision Risk Predictor** – screens a 6–24 hour window for close approaches, estimates collision probability using a simplified model, and compares avoidance manoeuvres.
3. **Space Defence Decision Centre** – eight scripted anomaly events, a transparent rule-based classifier and response-strategy ranking.
4. **ML Anomaly Lab** – separate browser dashboard for an Isolation Forest trained on generated synthetic telemetry. Includes model-vs-rule-baseline metrics and single-record inference.

## Run the original orbital dashboard

From the repository root:

```bash
python3 -m http.server 8000
```

Open `http://127.0.0.1:8000`. Select **ML Anomaly Lab** in the navigation to open the additional ML page (after following the setup below).

## Run the ML extension (Python 3.10+)

Create and activate a virtual environment, then install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r ml/requirements.txt
python ml/generate_data.py
python ml/train.py
```

The generator creates 12,000 labelled synthetic telemetry rows in `ml/data/telemetry.csv`. The model is a StandardScaler + Isolation Forest pipeline fitted on nominal training rows. A separate validation split is used to select the anomaly-score threshold; final metrics are calculated on an untouched test split. Precision, recall, F1, ROC-AUC, average precision and confusion matrices are saved to `ml/reports/metrics.json` for both the model and a transparent threshold baseline.

Start the API in a second terminal (with the virtual environment activated):

```bash
uvicorn ml.api:app --app-dir ml --reload --port 8001
```

Keep the static web server running on port 8000 and open `http://127.0.0.1:8000/ml/dashboard.html`. The ML page checks API health, displays test-set metrics and sends telemetry to `POST /predict`. Interactive API docs are available at `http://127.0.0.1:8001/docs`.

## Tests

Original JavaScript simulation tests:

```bash
node engine.test.js
```

ML extension tests:

```bash
python -m unittest ml/test_pipeline.py
```

The generated dataset and trained model are excluded from version control; run the generator and trainer locally to create them.

## Project layout

```
index.html          original orbital dashboard
style.css           dashboard theme and layout
engine.js           orbital maths, conjunction search and rule classifier
app.js              original dashboard interactions and visualisations
engine.test.js      JavaScript engine tests
ml/
  generate_data.py  reproducible labelled synthetic telemetry generator
  train.py          Isolation Forest training and held-out evaluation
  predict.py        shared batch inference helper
  api.py            FastAPI inference and metrics endpoints
  dashboard.html    browser UI for model evaluation and predictions
  test_pipeline.py  unit tests for generation and inference output
  requirements.txt  Python dependencies
  README.md         ML setup and usage notes
```

## Method and limitations

- **Orbital propagation:** two-body Keplerian motion; Kepler's equation solved by Newton iteration.
- **Conjunctions:** separation sampled every 20 seconds; local minima refined with golden-section search.
- **Collision probability:** simplified isotropic Gaussian approximation, not a full covariance-based conjunction assessment.
- **ML anomaly detection:** Isolation Forest learns patterns from synthetic normal telemetry; injected off-nominal patterns provide labels for an educational benchmark.
- **Evaluation:** threshold selection occurs on a validation split and reported final metrics use a separate test split. Since the data patterns are artificial and deliberately injected, the metrics are not evidence of real-world fault-detection accuracy.
- **Operational limits:** no real TLE telemetry, SGP4 propagation, J2/drag perturbations, full covariance assessment or validated spacecraft fault labels. Do not use this prototype for live satellite operations, commands, or collision-avoidance decisions.

## Licence

MIT, see `LICENSE`.
