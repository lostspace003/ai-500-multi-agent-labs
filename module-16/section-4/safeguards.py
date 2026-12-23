"""Part 4: checks on the reviewers: own claims, approvals too fast to have read the case, and the second reviewer.
Run: python section-4/safeguards.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.util import rows  # noqa: E402

FAST_SECONDS, FAST_OVER_EUR = 30, 10000
FOUR_EYES_OVER_EUR = 100000


def findings(d):
    amount = float(d["amount_eur"])
    if d["reviewer"] == d["handler"]:
        yield "own claim"                                   # separation of duties
    if int(d["seconds_to_decide"]) < FAST_SECONDS and amount > FAST_OVER_EUR:
        yield "decided in under 30 s"                      # rubber-stamping
    if amount > FOUR_EYES_OVER_EUR and d["second_reviewer"] in ("", d["reviewer"]):
        yield "no second reviewer"                         # four-eyes rule


if __name__ == "__main__":
    data = rows("data/approvals/decisions-2026-11.csv")
    found = [(d, f) for d in data for f in findings(d)]
    print(f"{len(data)} decisions, {len(found)} findings")
    for kind, n in Counter(f for _, f in found).items():
        print(f"  {kind:24} {n}")
    fast = Counter(d["reviewer"] for d, f in found if f.startswith("decided"))
    print("  fast approvals by reviewer:", dict(fast))
