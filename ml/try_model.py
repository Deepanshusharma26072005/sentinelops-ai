"""Try the trained model on made-up situations."""

from ml.detector import assess, load

SAMPLES = {
    "normal traffic": [4.0, 0.02, 0.07],
    "traffic burst": [45.0, 0.02, 0.09],
    "error storm": [4.5, 0.70, 0.05],
    "slow responses": [4.0, 0.02, 0.90],
}


def main():
    bundle = load()
    for label, values in SAMPLES.items():
        result = assess(bundle, values)
        verdict = "ANOMALY" if result["anomaly"] else "normal"
        reasons = ", ".join(
            f"{name} is {z:+.0f} std from normal"
            for name, z in result["deviations"].items()
        )
        print(f"{label:16} {verdict:8} score={result['score']:+.3f}  {reasons}")


if __name__ == "__main__":
    main()
