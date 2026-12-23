"""Part 5: tail sampling (all errors, 10% of slow, 1% of the rest) and two alert rules over minute metrics.
Run: python section-5/sampling.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import hashlib  # noqa: E402
from statistics import median  # noqa: E402

from common.util import rows  # noqa: E402

SLOW_MS = 5000
RATES = {"error": 1.0, "slow": 0.10, "ok": 0.01}


def keep(trace):
    kind = "error" if trace["status"] == "error" else "slow" if int(trace["duration_ms"]) > SLOW_MS else "ok"
    bucket = int(hashlib.sha256(trace["trace_id"].encode()).hexdigest()[:8], 16) / 0xFFFFFFFF   # same decision for every span of the trace
    return kind, bucket < RATES[kind]


def latency_alert(minutes, window=10, baseline=60, factor=1.5):
    fired = []
    for i in range(baseline + window, len(minutes) + 1):
        base = median(int(m["p95_ms"]) for m in minutes[i - window - baseline:i - window])
        recent = [int(m["p95_ms"]) for m in minutes[i - window:i]]
        if all(v > factor * base for v in recent):
            fired.append((minutes[i - 1]["minute"], base, recent[-1]))
    return fired


def error_alert(minutes, window=5, limit=0.05):
    fired = []
    for i in range(window, len(minutes) + 1):
        w = minutes[i - window:i]
        rate = sum(int(m["errors"]) for m in w) / sum(int(m["requests"]) for m in w)
        if rate > limit:
            fired.append((w[-1]["minute"], round(rate, 3)))
    return fired


if __name__ == "__main__":
    traces = rows("data/traces-2026-11-03.csv")
    kept = {"error": [0, 0], "slow": [0, 0], "ok": [0, 0]}
    for t in traces:
        kind, k = keep(t)
        kept[kind][0] += 1
        kept[kind][1] += k
    print("sampling:", {k: f"{v[1]} of {v[0]}" for k, v in kept.items()}, f"-> {sum(v[1] for v in kept.values())} of {len(traces)} traces stored")
    minutes = rows("data/metrics/assessor-minutes.csv")
    lat = latency_alert(minutes)
    err = error_alert(minutes)
    print(f"latency alert (P95 > 150% of the 1-h baseline for 10 min): first at {lat[0][0] if lat else '-'}"
          + (f", baseline {lat[0][1]:.0f} ms, now {lat[0][2]} ms" if lat else ""))
    print(f"error alert (> 5% in 5 min): first at {err[0][0] if err else '-'}" + (f", rate {err[0][1]}" if err else ""))
