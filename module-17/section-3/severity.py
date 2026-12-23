"""Part 3: when would the alert have fired, with a 60-minute and a 10-minute window, and at what severity?
Run: python section-3/severity.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.util import hm, load, rows  # noqa: E402

S = load("severity.yaml")
BASE = S["baseline_completion"]


def severity(completion, payout):
    drop = (BASE - completion) / BASE
    if payout == 0 or drop >= 0.50:
        return "P1"
    if drop >= 0.10:
        return "P2"
    return None


def first_alert(metrics, window_min):
    n = window_min // 5
    for i in range(n - 1, len(metrics)):
        win = metrics[i - n + 1: i + 1]
        completion = sum(float(m["claim_completion"]) for m in win) / n
        payout = min(float(m["payout_success"]) for m in win)
        level = severity(completion, payout)
        if level:
            return metrics[i]["window_end"], level, completion
    return None, None, None


if __name__ == "__main__":
    metrics = rows("data/metrics/claims-5min-2026-11-12.csv")
    for label, minutes in S["window_minutes"].items():
        when, level, completion = first_alert(metrics, minutes)
        print(f"{label:6} window {minutes:>2} min: alert at {hm(when)}  {level}  completion {completion:.1%}")
    print("P2 means:", S["levels"]["P2"]["when"], "| page", S["levels"]["P2"]["page"],
          "| status update every", S["levels"]["P2"]["update_every_min"], "min")
