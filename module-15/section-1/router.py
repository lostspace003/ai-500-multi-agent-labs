"""Part 1: tiers with quality floors: route each task to its tier, move up when quality is below the floor.
Run: python section-1/router.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.util import load, rows  # noqa: E402

CONF = load("tiers.yaml")
TIERS = {int(k): v for k, v in CONF["tiers"].items()}


def route(r):
    tier, cost, path = CONF["tasks"][r["task"]], 0.0, []
    while True:
        cost += TIERS[tier]["eur_per_request"]
        path.append(tier)
        if tier == 3 or float(r[f"quality_t{tier}"]) >= TIERS[tier]["floor"]:
            break
        tier += 1                                    # below the floor: escalate, never return a cheap bad answer
    human = tier == 3 and int(r["payout_eur"]) > TIERS[3]["human_review_over_eur"]
    return tier, cost, path, human


if __name__ == "__main__":
    data = rows("data/requests-2026-11.csv")
    before = sum(TIERS[int(r["tier_before"])]["eur_per_request"] for r in data)
    routed = [route(r) for r in data]
    after = sum(c for _, c, _, _ in routed)
    mix_b = Counter(int(r["tier_before"]) for r in data)
    mix_a = Counter(t for t, _, _, _ in routed)
    pct = lambda m: " / ".join(f"{m[t] / len(data):.0%}" for t in (1, 2, 3))  # noqa: E731
    print(f"{len(data)} requests")
    print(f"  before: tiers {pct(mix_b)}  EUR {before:,.2f}")
    print(f"  after:  tiers {pct(mix_a)}  EUR {after:,.2f}  ({1 - after / before:.0%} less)")
    print(f"  escalated by the floor: {sum(len(p) > 1 for _, _, p, _ in routed)}; human review (tier 3, payout > EUR 50,000): "
          f"{sum(h for *_, h in routed)}")
    print("  escalations by task:", dict(Counter(r["task"] for r, (_, _, p, _) in zip(data, routed) if len(p) > 1)))
