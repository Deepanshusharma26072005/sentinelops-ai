"""Try the trained model on made-up situations."""

import joblib
import numpy as np

SAMPLES = {
    "normal traffic": [4.0, 0.02, 0.07],
    "traffic burst": [45.0, 0.02, 0.09],
    "error storm": [4.5, 0.70, 0.05],
    "slow responses": [4.0, 0.02, 0.90],
}


def main():
    bundle = joblib.load("models/detector.joblib")
    scaler, model = bundle["scaler"], bundle["model"]
    for label, values in SAMPLES.items():
        scaled = scaler.transform(np.array([values]))
        verdict = "ANOMALY" if model.predict(scaled)[0] == -1 else "normal"
        score = model.decision_function(scaled)[0]
        print(f"{label:16} {verdict:8} score={score:+.3f}")


if __name__ == "__main__":
    main()
