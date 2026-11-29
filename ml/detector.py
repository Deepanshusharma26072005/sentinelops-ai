"""Anomaly detector: Isolation Forest plus a simple deviation check."""

import joblib
import numpy as np

Z_LIMIT = 4.0


def load(path="models/detector.joblib"):
    return joblib.load(path)


def assess(bundle, values, z_limit=Z_LIMIT):
    """Check one reading: [req_rate, error_ratio, avg_latency]."""
    scaler, model = bundle["scaler"], bundle["model"]
    z_scores = scaler.transform(np.array([values]))
    forest_flag = bool(model.predict(z_scores)[0] == -1)
    score = float(model.decision_function(z_scores)[0])
    deviations = {
        name: float(z)
        for name, z in zip(bundle["features"], z_scores[0])
        if abs(z) >= z_limit
    }
    return {
        "anomaly": forest_flag or bool(deviations),
        "score": score,
        "forest_flag": forest_flag,
        "deviations": deviations,
    }
