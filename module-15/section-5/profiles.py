"""Part 5: each service profile against its latency and cost targets.
Run: python section-5/profiles.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402
from statistics import mean, quantiles  # noqa: E402

from common.util import load, rows  # noqa: E402

PROFILES = load("profiles.yaml")["profiles"]

if __name__ == "__main__":
    groups = defaultdict(list)
    for r in rows("data/profiles-2026-11.csv"):
        groups[r["profile"]].append(r)
    for name, target in PROFILES.items():
        rs = groups[name]
        p95 = quantiles([float(r["latency_s"]) for r in rs], n=20)[18]
        eur = mean(float(r["eur"]) for r in rs)
        tiers = max(int(r["tier"]) for r in rs)
        ok = p95 <= target["p95_s"] and eur <= target["eur_per_request"] and tiers <= target["max_tier"]
        print(f"{name:9} {len(rs):>4} requests  P95 {p95:4.1f} s (target {target['p95_s']})  "
              f"EUR {eur:.4f}/request (target {target['eur_per_request']})  max tier {tiers}  -> {'OK' if ok else 'MISS'}")
