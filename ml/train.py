"""Train an anomaly detector on normal traffic and save it."""

import argparse
import csv
import os

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

FEATURES = ["req_rate", "error_ratio", "avg_latency"]


def load_rows(path, min_rate):
    rows = []
    with open(path) as handle:
        for row in csv.DictReader(handle):
            rows.append([float(row[name]) for name in FEATURES])
    data = np.array(rows)
    busy = data[data[:, 0] >= min_rate]
    return data, busy


def main():
    parser = argparse.ArgumentParser(description="Train the anomaly detector")
    parser.add_argument("--data", default="data/normal.csv")
    parser.add_argument("--out", default="models/detector.joblib")
    parser.add_argument("--min-rate", type=float, default=1.0)
    args = parser.parse_args()

    data, busy = load_rows(args.data, args.min_rate)
    print(f"rows in file: {len(data)}, used for training: {len(busy)}")
    if len(busy) < 40:
        raise SystemExit("Too little busy traffic. Run the traffic script again.")

    scaler = StandardScaler().fit(busy)
    scaled = scaler.transform(busy)
    model = IsolationForest(n_estimators=200, contamination=0.01, random_state=42)
    model.fit(scaled)

    flagged = int((model.predict(scaled) == -1).sum())
    print(f"training rows flagged as unusual: {flagged} of {len(busy)}")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    joblib.dump({"scaler": scaler, "model": model, "features": FEATURES}, args.out)
    print(f"saved model to {args.out}")
    for name, mean, std in zip(FEATURES, scaler.mean_, scaler.scale_):
        print(f"  normal {name:12} mean={mean:.3f} std={std:.3f}")


if __name__ == "__main__":
    main()
