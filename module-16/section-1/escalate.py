"""Part 1: decide per proposed action whether it runs, goes to a handler, or to a senior handler.
Run: python section-1/escalate.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.util import load, rows  # noqa: E402

T = load("thresholds.yaml")


def decide(a):
    amount, claims = float(a["amount_eur"]), int(a["claims_affected"])
    if amount > T["senior_over_eur"]:
        return "senior", "amount"
    if claims > T["bulk_claims"]:
        return "senior", "bulk"
    flags = {"policy_exception": a["policy_exception"] == "1",
             "not_reversible": a["reversible"] == "0",
             "ambiguous": a["ambiguous"] == "1"}
    for reason in T["always_review"]:          # regardless of confidence
        if flags[reason]:
            return "review", reason
    if amount > T["auto_limit_eur"]:
        return "review", "amount"
    if float(a["confidence"]) < T["min_confidence"]:
        return "review", "confidence"
    return "auto", ""


if __name__ == "__main__":
    actions = rows("data/actions-2026-11.csv")
    decided = [(a, *decide(a)) for a in actions]
    route = Counter(r for _, r, _ in decided)
    print(f"{len(actions)} proposed actions")
    for r in ("auto", "review", "senior"):
        print(f"  {r:7} {route[r]:>4}  ({route[r] / len(actions):.1%})")
    print("  reasons:", dict(Counter(w for _, r, w in decided if w)))
    for a, r, w in decided:
        if a["action_id"] in ("ACT-0412", "ACT-0097"):
            print(f"  {a['action_id']} {a['action']} EUR {float(a['amount_eur']):,.0f} "
                  f"confidence {a['confidence']} -> {r} ({w})")
