from ml.alerting import AlertGate


def reading(anomaly, deviations=None):
    return {"anomaly": anomaly, "deviations": deviations or {}}


def test_short_blip_does_not_alert():
    gate = AlertGate(confirm=3, forest_confirm=4)
    results = [gate.update(reading(True)) for _ in range(2)]
    results.append(gate.update(reading(False)))
    assert results == [None, None, None]


def test_strong_deviation_alerts_after_confirm():
    gate = AlertGate(confirm=3, forest_confirm=4)
    results = [gate.update(reading(True, {"req_rate": 30.0})) for _ in range(3)]
    assert results == [None, None, "alert"]


def test_forest_only_needs_more_readings():
    gate = AlertGate(confirm=3, forest_confirm=4)
    results = [gate.update(reading(True)) for _ in range(4)]
    assert results == [None, None, None, "alert"]


def test_alert_fires_once_then_resolves():
    gate = AlertGate(confirm=3, forest_confirm=4)
    results = [gate.update(reading(True, {"avg_latency": 20.0})) for _ in range(5)]
    results.append(gate.update(reading(False)))
    assert results == [None, None, "alert", None, None, "resolved"]


def test_idle_reset_ends_an_alert():
    gate = AlertGate(confirm=3, forest_confirm=4)
    for _ in range(3):
        gate.update(reading(True, {"error_ratio": 50.0}))
    assert gate.reset() is True
    assert gate.reset() is False
