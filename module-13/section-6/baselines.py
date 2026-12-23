"""Part 6: 14-day rolling baselines per behaviour metric, z-scores, and correlated anomalies grouped into one incident.
Run: python section-6/baselines.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from statistics import mean, pstdev  # noqa: E402

from common.util import rows  # noqa: E402

METRICS = ["damage_routing_share", "assessor_latency_s", "assessor_tokens", "human_escalation"]
WINDOW, Z = 14, 3.0


def anomalies(days):
    found = []
    for i in range(WINDOW, len(days)):
        for m in METRICS:
            history = [float(d[m]) for d in days[i - WINDOW:i]]
            mu, sigma = mean(history), pstdev(history) or 1e-9
            z = (float(days[i][m]) - mu) / sigma
            if abs(z) > Z:
                found.append({"date": days[i]["date"], "metric": m, "value": float(days[i][m]), "baseline": round(mu, 3), "z": round(z, 1)})
    return found


def correlate(found, days):
    """Anomalies that start on the same day are one incident; the deploy that day is the first suspect."""
    by_day = {}
    for a in found:
        by_day.setdefault(a["date"], []).append(a)
    first = min(by_day) if by_day else None
    deploys = {d["date"]: d["deploys"] for d in days}
    return first, by_day.get(first, []), deploys.get(first, "")


if __name__ == "__main__":
    days = rows("data/metrics/daily-2026.csv")
    found = anomalies(days)
    for a in found:
        print(f"{a['date']} {a['metric']:22} {a['value']:>8} baseline {a['baseline']:>8} z {a['z']:>6}")
    first, group, deploy = correlate(found, days)
    print(f"\nincident: {len(group)} metrics moved on {first} together; deploy that day: {deploy or 'none'}")
