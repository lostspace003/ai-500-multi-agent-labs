"""Part 2: model retirement dates against what each agent runs; a 90/60/30-day plan, customer-facing first.
Run: python section-2/models.py [today]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from datetime import date, timedelta  # noqa: E402

from common.util import load  # noqa: E402

MODELS = load("models.yaml")


def plan(revisions, today):
    out = []
    for r in revisions:
        retire = date.fromisoformat(MODELS["models"][r["model"]]["retirement"])
        days = (retire - today).days
        if days <= 180:
            front = r["app"] in MODELS["customer_facing"]
            steps = {d: (retire - timedelta(days=d)).isoformat() for d in (90, 60, 30)}
            out.append({"agent": r["app"], "version": r["version"], "model": r["model"], "days_left": days,
                        "priority": 3 if r["trafficWeight"] == 0 else (1 if front else 2), "steps": steps})
    return sorted(out, key=lambda p: (p["priority"], p["days_left"]))


if __name__ == "__main__":
    today = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2026, 10, 20)
    revisions = load("data/inventory/revisions.json")
    for p in plan(revisions, today):
        action = "delete the revision" if p["priority"] == 3 else "migrate"
        print(f"P{p['priority']} {p['agent']:20} {p['version']:7} {p['model']}: {p['days_left']} days left -> {action}")
        if p["priority"] < 3:
            for d, when in p["steps"].items():
                print(f"     T-{d} {when}: {MODELS['migration_steps'][d]}")
