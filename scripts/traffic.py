"""Send fake traffic to the demo app (normal or abnormal) for testing."""

import argparse
import random
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "http://localhost:8000"

NORMAL_MIX = [("/", 60), ("/health", 30), ("/slow", 8), ("/error", 2)]
MIXES = {
    "normal": NORMAL_MIX,
    "errors": [("/", 20), ("/health", 10), ("/error", 70)],
    "slow": [("/", 20), ("/health", 10), ("/slow", 70)],
    "burst": NORMAL_MIX,
}


def hit(path):
    try:
        with urllib.request.urlopen(BASE_URL + path, timeout=10) as response:  # nosec B310
            response.read()
    except Exception:
        pass


def pick(mix):
    paths = [path for path, _ in mix]
    weights = [weight for _, weight in mix]
    return random.choices(paths, weights=weights)[0]


def run(mode, minutes):
    mix = MIXES[mode]
    end = time.time() + minutes * 60
    with ThreadPoolExecutor(max_workers=80) as pool:
        while time.time() < end:
            rate = random.uniform(40, 60) if mode == "burst" else random.uniform(3, 8)
            minute_end = min(time.time() + 60, end)
            print(f"[traffic] mode={mode} target ~{rate:.0f} requests/second", flush=True)
            while time.time() < minute_end:
                pool.submit(hit, pick(mix))
                time.sleep(random.expovariate(rate))


def main():
    parser = argparse.ArgumentParser(description="Generate demo traffic")
    parser.add_argument("--mode", choices=sorted(MIXES), default="normal")
    parser.add_argument("--minutes", type=float, default=1)
    args = parser.parse_args()
    run(args.mode, args.minutes)
    print("[traffic] done")


if __name__ == "__main__":
    main()
