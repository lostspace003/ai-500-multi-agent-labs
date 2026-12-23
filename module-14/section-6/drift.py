"""Part 6: drift after release: canary cases, historical failures and a 1% production sample, week by week.
Run: python section-6/drift.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from common.util import read, rows  # noqa: E402

LIMITS = {"canary_pass": 0.95, "historical_pass": 0.92}
SAMPLE_DROP = 0.02


def check(weeks, baseline):
    out = []
    for w in weeks:
        reasons = [f"{k} {float(w[k]):.0%} < {v:.0%}" for k, v in LIMITS.items() if float(w[k]) < v]
        if baseline - float(w["sample_completion"]) > SAMPLE_DROP:
            reasons.append(f"sample completion {float(w['sample_completion']):.0%} (n={w['sample_n']})")
        out.append((w["week"], w["model_version"], reasons))
    return out


if __name__ == "__main__":
    baseline = json.loads(read("baseline.json"))["system"]["task_completion"]
    previous = None
    for week, model, reasons in check(rows("data/drift/weekly.csv"), baseline):
        change = f"  <- model changed to {model}" if previous and model != previous else ""
        print(f"{week}  {'DRIFT: ' + '; '.join(reasons) if reasons else 'ok'}{change}")
        previous = model
