"""Live anomaly detector: watches Prometheus and prints alerts."""

import argparse
import json
import os
import time

from ml.alerting import AlertGate
from ml.collect import QUERIES, clean
from ml.detector import assess, load
from ml.explain import explain
from ml.prometheus import query_range

LOG_PATH = "logs/alerts.jsonl"


def latest(series):
    if not series:
        return 0.0
    return series[max(series)]


def read_metrics(base_url):
    end = time.time()
    start = end - 30
    values = {
        name: clean(latest(query_range(base_url, expr, start, end, 10)))
        for name, expr in QUERIES.items()
    }
    rate = values["req_rate"]
    ratio = values["error_rate"] / rate if rate > 0 else 0.0
    return [rate, ratio, values["avg_latency"]]


def log_alert(info, values):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    entry = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "severity": info["severity"],
        "summary": info["summary"],
        "actions": info["actions"],
        "values": {
            "req_rate": round(values[0], 3),
            "error_ratio": round(values[1], 3),
            "avg_latency": round(values[2], 3),
        },
    }
    with open(LOG_PATH, "a") as handle:
        handle.write(json.dumps(entry) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Live anomaly detector")
    parser.add_argument("--url", default="http://localhost:9090")
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--confirm", type=int, default=3)
    parser.add_argument("--forest-confirm", type=int, default=4)
    parser.add_argument("--min-rate", type=float, default=1.0)
    args = parser.parse_args()

    bundle = load()
    gate = AlertGate(args.confirm, args.forest_confirm)
    print(f"[live] watching {args.url} every {args.interval}s (Ctrl+C to stop)")
    while True:
        stamp = time.strftime("%H:%M:%S")
        try:
            values = read_metrics(args.url)
        except Exception as error:
            print(f"[live] {stamp} cannot read Prometheus: {error}", flush=True)
            time.sleep(args.interval)
            continue

        rate, ratio, latency = values
        line = (
            f"[live] {stamp} rate={rate:.1f}/s "
            f"errors={ratio:.1%} latency={latency:.2f}s"
        )
        if rate < args.min_rate:
            print(f"{line} -> idle (not enough traffic to judge)", flush=True)
            if gate.reset():
                print(f"[RESOLVED] {stamp} no more traffic to judge", flush=True)
        else:
            result = assess(bundle, values)
            verdict = "ANOMALY" if result["anomaly"] else "normal"
            print(f"{line} -> {verdict}", flush=True)
            event = gate.update(result)
            if event == "alert":
                info = explain(bundle, values, result)
                print(f"[ALERT] {stamp} ({info['severity']}) {info['summary']}", flush=True)
                for action in info["actions"]:
                    print(f"        next: {action}", flush=True)
                log_alert(info, values)
            elif event == "resolved":
                print(f"[RESOLVED] {stamp} traffic looks normal again", flush=True)
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[live] stopped")
