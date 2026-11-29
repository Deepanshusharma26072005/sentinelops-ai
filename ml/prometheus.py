"""Small helper for reading numbers from the Prometheus HTTP API."""

import json
import urllib.parse
import urllib.request


def query_range(base_url, expr, start, end, step):
    """Return {timestamp: value} for the first series the query returns."""
    if not base_url.startswith(("http://", "https://")):
        raise ValueError("Prometheus URL must start with http:// or https://")
    params = urllib.parse.urlencode(
        {"query": expr, "start": start, "end": end, "step": step}
    )
    url = f"{base_url}/api/v1/query_range?{params}"
    with urllib.request.urlopen(url, timeout=10) as response:  # nosec B310
        payload = json.load(response)
    if payload.get("status") != "success":
        raise RuntimeError(f"Prometheus query failed: {payload}")
    result = payload["data"]["result"]
    if not result:
        return {}
    return {float(ts): float(value) for ts, value in result[0]["values"]}
