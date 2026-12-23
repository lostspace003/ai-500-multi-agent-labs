"""Part 6: an A/B test of a cheaper coverage tier, with a circuit breaker that stops it when quality falls.
Run: python section-6/breaker.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402

from common.util import rows  # noqa: E402

MAX_DROP, DAYS = 0.03, 2           # trip when completion is 3+ points below control for 2 days in a row


def breaker(data):
    by_day = defaultdict(dict)
    for r in data:
        by_day[r["date"]][r["arm"]] = r
    streak = 0
    for day in sorted(by_day):
        c, t = by_day[day]["control"], by_day[day]["mini-coverage"]
        gap = float(c["completion"]) - float(t["completion"])
        streak = streak + 1 if gap >= MAX_DROP else 0
        saving = 1 - float(t["eur_per_request"]) / float(c["eur_per_request"])
        print(f"{day}  control {float(c['completion']):.1%}  test {float(t['completion']):.1%}  gap {gap:+.1%}  "
              f"saving {saving:.0%}  reopen {float(t['reopen']):.1%}  thumbs down {float(t['thumbs_down']):.1%}")
        if streak >= DAYS:
            return day
    return None


if __name__ == "__main__":
    tripped = breaker(rows("data/experiments/coverage-tier.csv"))
    print(f"\ncircuit breaker: {'TRIPPED on ' + tripped + ', all coverage traffic back to tier 2' if tripped else 'not tripped'}")
