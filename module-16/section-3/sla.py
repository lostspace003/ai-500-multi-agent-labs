"""Part 3: response times against the targets, and the timeout rule for requests nobody answered.
Run: python section-3/sla.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.util import jsonl, load, ts  # noqa: E402

S = load("sla.yaml")


def on_timeout(req):
    if req["action"] == "goodwill" and req["amount_eur"] < S["on_timeout"]["goodwill_under_eur"]:
        return "auto-approved"
    return "escalated to " + S["backup_queue"]


if __name__ == "__main__":
    events = jsonl("data/approvals/events-2026-11.jsonl")
    requested = {e["approval_id"]: e for e in events if e["event"] == "requested"}
    decided = {e["approval_id"]: e for e in events if e["event"] == "decided"}
    result = Counter()
    for aid, req in requested.items():
        target = S["targets_hours"][req["priority"]]
        if aid in decided:
            hours = (ts(decided[aid]["at"]) - ts(req["at"])).total_seconds() / 3600
            result["within target" if hours <= target else "late"] += 1
        else:
            result[on_timeout(req)] += 1
    print(f"{len(requested)} approval requests "
          f"({sum(r['priority'] == 'urgent' for r in requested.values())} urgent, target 1 h; others 4 h)")
    for k, v in result.most_common():
        print(f"  {k:32} {v:>4}")
