"""Download metric history from Prometheus and save it as a CSV file."""

import argparse
import csv
import math
import os
import time

from ml.prometheus import query_range

QUERIES = {
    "req_rate": 'sum(rate(http_requests_total{path!="/metrics"}[1m]))',
    "error_rate": (
        'sum(rate(http_requests_total{path!="/metrics",status=~"5.."}[1m]))'
    ),
    "avg_latency": (
        'sum(rate(http_request_duration_seconds_sum{path!="/metrics"}[1m]))'
        ' / sum(rate(http_request_duration_seconds_count{path!="/metrics"}[1m]))'
    ),
}
COLUMNS = ["timestamp", "req_rate", "error_ratio", "avg_latency"]


def clean(value):
    if value is None or math.isnan(value) or math.isinf(value):
        return 0.0
    return value


def collect(base_url, minutes, step):
    end = time.time()
    start = end - minutes * 60
    series = {
        name: query_range(base_url, expr, start, end, step)
        for name, expr in QUERIES.items()
    }
    rows = []
    for stamp in sorted(series["req_rate"]):
        req = clean(series["req_rate"].get(stamp))
        err = clean(series["error_rate"].get(stamp))
        latency = clean(series["avg_latency"].get(stamp))
        ratio = err / req if req > 0 else 0.0
        rows.append([stamp, round(req, 4), round(ratio, 4), round(latency, 4)])
    return rows


def main():
    parser = argparse.ArgumentParser(description="Save Prometheus metrics to CSV")
    parser.add_argument("--url", default="http://localhost:9090")
    parser.add_argument("--minutes", type=int, default=20)
    parser.add_argument("--step", type=int, default=10)
    parser.add_argument("--out", default="data/normal.csv")
    args = parser.parse_args()

    rows = collect(args.url, args.minutes, args.step)
    if not rows:
        raise SystemExit("No data found. Is Prometheus up and is the app getting traffic?")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {args.out}")
    for index, name in enumerate(COLUMNS[1:], start=1):
        values = [row[index] for row in rows]
        mean = sum(values) / len(values)
        print(f"{name:12} min={min(values):.3f} mean={mean:.3f} max={max(values):.3f}")


if __name__ == "__main__":
    main()
