"""Lightweight tests for synthetic telemetry generation and inference formatting."""
import unittest

import numpy as np

try:
    from .generate_data import FEATURES, generate
    from .predict import predict_records
except ImportError:  # Support running this test file directly from ml/.
    from generate_data import FEATURES, generate
    from predict import predict_records


class FixedModel:
    def decision_function(self, frame):
        # IsolationForest's decision_function: higher means more normal.
        return np.array([0.2, -0.2], dtype=float)


class PipelineTests(unittest.TestCase):
    def test_generator_is_reproducible_and_labelled(self):
        first = generate(1000, seed=17)
        second = generate(1000, seed=17)
        self.assertTrue(first.equals(second))
        self.assertEqual(int(first["is_anomaly"].sum()), 80)
        self.assertTrue(set(first["is_anomaly"].unique()).issubset({0, 1}))

    def test_predict_records_returns_scores_and_flags(self):
        rows = [{name: 0.0 for name in FEATURES} for _ in range(2)]
        bundle = {"model": FixedModel(), "features": FEATURES, "threshold": 0.1}
        results = predict_records(rows, bundle)
        self.assertEqual(len(results), 2)
        self.assertFalse(results[0]["is_anomaly"])
        self.assertTrue(results[1]["is_anomaly"])
        self.assertEqual(results[0]["severity"], "NORMAL")
        self.assertEqual(results[1]["severity"], "HIGH")
        self.assertAlmostEqual(results[1]["anomaly_score"], 0.2)


if __name__ == "__main__":
    unittest.main()
