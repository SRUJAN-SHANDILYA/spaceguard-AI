"""Generate labelled synthetic satellite telemetry for experiments.
All values are synthetic and intended for demonstration, not flight use.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

FEATURES = ["altitude_km", "speed_kms", "along_track_error_km",
            "cross_track_error_km", "attitude_rate_dps", "bus_power_deviation_pct",
            "signal_to_noise_db", "packet_loss_pct", "temperature_c"]

def generate(n: int = 12000, seed: int = 42) -> pd.DataFrame:
    if n < 100:
        raise ValueError("n must be at least 100")
    rng = np.random.default_rng(seed)
    # Nominal LEO-like operating envelope. These are synthetic ranges.
    altitude = rng.normal(550, 18, n)
    speed = rng.normal(7.58, 0.12, n)
    along = rng.normal(0, 0.08, n)
    cross = rng.normal(0, 0.06, n)
    attitude = np.abs(rng.normal(0.025, 0.012, n))
    power = rng.normal(0, 2.5, n)
    snr = rng.normal(22, 2.8, n)
    loss = np.clip(rng.normal(0.8, 0.6, n), 0, None)
    temp = rng.normal(18, 4, n)
    X = np.column_stack([altitude, speed, along, cross, attitude, power, snr, loss, temp])
    y = np.zeros(n, dtype=int)

    # Inject several physically-inspired *synthetic* off-nominal patterns.
    count = max(1, int(n * 0.08))
    idx = rng.choice(n, count, replace=False)
    half = count // 2
    a, b = idx[:half], idx[half:]
    # Unexpected manoeuvre / orbital deviation
    X[a, 2] += rng.choice([-1, 1], len(a)) * rng.uniform(0.5, 2.5, len(a))
    X[a, 3] += rng.choice([-1, 1], len(a)) * rng.uniform(0.3, 1.4, len(a))
    X[a, 1] += rng.choice([-1, 1], len(a)) * rng.uniform(0.15, 0.5, len(a))
    # Bus / communications anomalies
    X[b, 4] += rng.uniform(0.15, 0.8, len(b))
    X[b, 5] += rng.choice([-1, 1], len(b)) * rng.uniform(12, 35, len(b))
    X[b, 6] -= rng.uniform(7, 15, len(b))
    X[b, 7] += rng.uniform(15, 55, len(b))
    y[idx] = 1

    df = pd.DataFrame(X, columns=FEATURES)
    df.insert(0, "timestamp_s", np.arange(n, dtype=int) * 10)
    df["is_anomaly"] = y
    return df

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=int, default=12000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", default="ml/data/telemetry.csv")
    args = p.parse_args()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    df = generate(args.rows, args.seed)
    df.to_csv(out, index=False)
    print(f"Wrote {len(df):,} synthetic rows to {out} ({df.is_anomaly.sum():,} injected anomalies)")

if __name__ == "__main__":
    main()
