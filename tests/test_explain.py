from types import SimpleNamespace

from ml.explain import explain

BUNDLE = {
    "features": ["req_rate", "error_ratio", "avg_latency"],
    "scaler": SimpleNamespace(mean_=[4.4, 0.017, 0.096], scale_=[1.0, 0.012, 0.023]),
}


def make(deviations):
    return {"anomaly": True, "score": 0.0, "forest_flag": False, "deviations": deviations}


def test_slow_responses_are_explained():
    info = explain(BUNDLE, [4.0, 0.02, 0.9], make({"avg_latency": 35.0}))
    assert "slower than normal" in info["summary"]
    assert info["severity"] == "HIGH"
    assert info["actions"]


def test_error_storm_is_high_severity():
    info = explain(BUNDLE, [4.5, 0.7, 0.05], make({"error_ratio": 57.0}))
    assert "failing" in info["summary"]
    assert info["severity"] == "HIGH"


def test_traffic_burst_is_explained():
    info = explain(BUNDLE, [45.0, 0.02, 0.09], make({"req_rate": 39.0}))
    assert "higher than normal" in info["summary"]


def test_small_deviation_is_medium():
    info = explain(BUNDLE, [6.0, 0.02, 0.1], make({"req_rate": 5.0}))
    assert info["severity"] == "MEDIUM"


def test_unusual_combination_without_deviation():
    info = explain(BUNDLE, [4.0, 0.02, 0.07], make({}))
    assert "unusual combination" in info["summary"]
