"""Part 6: four collaboration metrics per claim type, and a release gate with thresholds."""
import csv
import json
import statistics
import sys
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMITS = {"acceptance": float(sys.argv[1]) if len(sys.argv) > 1 else 0.95, "steps_drift": 0.10, "cost_drift": 0.20, "replans_max": 2}
BASELINE = {"property": 4100, "motor": 400}                       # tokens per claim, last week


def load_rows():
    path = ROOT / "data" / "out" / "trail.csv"
    if path.exists():
        with path.open(encoding="utf-8") as f:
            return [{k: float(v) if k not in ("claim", "claim_type") else v for k, v in r.items()} for r in csv.DictReader(f)]
    # sample rows so the gate can run before Parts 2-5 have written a trail
    return [{"claim": "CLM-77412", "claim_type": "property", "steps_planned": 5, "steps_run": 6, "handoffs": 5, "handoffs_ok": 5, "tokens": 4300, "replans": 1},
            {"claim": "CLM-77418", "claim_type": "property", "steps_planned": 3, "steps_run": 3, "handoffs": 2, "handoffs_ok": 2, "tokens": 3900, "replans": 0},
            {"claim": "CLM-77421", "claim_type": "property", "steps_planned": 4, "steps_run": 4, "handoffs": 3, "handoffs_ok": 3, "tokens": 4200, "replans": 0},
            {"claim": "CLM-77460", "claim_type": "motor", "steps_planned": 1, "steps_run": 1, "handoffs": 0, "handoffs_ok": 0, "tokens": 410, "replans": 0},
            {"claim": "CLM-77425", "claim_type": "property", "steps_planned": 3, "steps_run": 3, "handoffs": 20, "handoffs_ok": 19, "tokens": 4000, "replans": 0}]


def metrics(rows):
    table = {}
    rows = sorted(rows, key=lambda r: r["claim_type"])
    for kind, group in groupby(rows, key=lambda r: r["claim_type"]):
        rs = list(group)
        sent = sum(r["handoffs"] for r in rs)                     # no handoffs (a one-step plan) counts as 100%
        table[kind] = {"acceptance": sum(r["handoffs_ok"] for r in rs) / sent if sent else 1.0,
                       "steps_drift": abs(statistics.mean(r["steps_run"] for r in rs) / statistics.mean(r["steps_planned"] for r in rs) - 1),
                       "tokens": statistics.mean(r["tokens"] for r in rs), "replans": max(r["replans"] for r in rs)}
    return table


def gate(table):
    red = []
    for kind, m in table.items():
        cost_drift = abs(m["tokens"] / BASELINE.get(kind, m["tokens"]) - 1)
        checks = [("acceptance", m["acceptance"] < LIMITS["acceptance"]), ("steps", m["steps_drift"] > LIMITS["steps_drift"]),
                  ("cost", cost_drift > LIMITS["cost_drift"]), ("replans", m["replans"] > LIMITS["replans_max"])]
        red += [(kind, name) for name, bad in checks if bad]
    print(json.dumps(table, indent=2))
    if red:
        raise SystemExit(f"release blocked: {red}")
    print("release allowed")


if __name__ == "__main__":
    gate(metrics(load_rows()))
