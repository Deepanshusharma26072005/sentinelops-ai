"""Turn detector results into plain-language explanations."""

HIGH_Z = 10.0


def _traffic(value, mean, z):
    if z > 0:
        times = value / mean if mean > 0 else 0
        return (
            f"traffic is about {times:.0f}x higher than normal "
            f"({value:.1f} requests/s vs about {mean:.1f})",
            "check whether the traffic is expected (campaign, bot, retry loop) "
            "and whether the app can scale",
        )
    return (
        f"traffic dropped to {value:.1f} requests/s (normal is about {mean:.1f})",
        "check for an upstream outage, a routing or DNS problem, or a broken client",
    )


def _errors(value, mean, z):
    return (
        f"{value:.0%} of requests are failing (normal is about {mean:.1%})",
        "check recent deployments and the app logs, and consider rolling back",
    )


def _latency(value, mean, z):
    if z > 0:
        times = value / mean if mean > 0 else 0
        return (
            f"responses take {value:.2f}s on average, about {times:.0f}x slower "
            f"than normal ({mean:.2f}s)",
            "look at CPU and memory use, slow database queries, "
            "or a slow downstream service",
        )
    return (
        f"responses are unusually fast ({value:.2f}s vs about {mean:.2f}s)",
        "check that requests are not failing early or skipping real work",
    )


EXPLAINERS = {
    "req_rate": _traffic,
    "error_ratio": _errors,
    "avg_latency": _latency,
}


def explain(bundle, values, result):
    """Return {'severity', 'summary', 'actions'} for one anomaly."""
    features = bundle["features"]
    scaler = bundle["scaler"]
    deviations = result["deviations"]
    findings, actions = [], []
    for name, z in deviations.items():
        index = features.index(name)
        text, action = EXPLAINERS[name](values[index], scaler.mean_[index], z)
        findings.append(text)
        actions.append(action)

    if findings:
        biggest = max(abs(z) for z in deviations.values())
        high = "error_ratio" in deviations or biggest >= HIGH_Z
        severity = "HIGH" if high else "MEDIUM"
        summary = "; ".join(findings)
    else:
        severity = "MEDIUM"
        pairs = ", ".join(f"{n}={v:.3g}" for n, v in zip(features, values))
        summary = f"an unusual combination of values: {pairs}"
        actions = ["compare with the Grafana dashboard to see which number is drifting"]
    return {
        "severity": severity,
        "summary": summary[:1].upper() + summary[1:],
        "actions": actions,
    }
