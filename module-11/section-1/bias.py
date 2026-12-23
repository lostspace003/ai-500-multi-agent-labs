"""Part 1: how a bias compounds along the chain: rates per segment at each stage, and the parity ratio.
Run: python section-1/bias.py data/decisions-2026-09.csv"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.util import rows  # noqa: E402

STAGES = {"intake: late flag": "intake_late_flag", "fraud: red flag": "fraud_flag", "outcome: escalated": "escalated"}
FLOOR = 0.8                                      # four-fifths rule on the parity ratio


def segment(row):
    return "wilhelmsburg" if row["district"] == "wilhelmsburg" else "other districts"


def rates(data, field):
    groups = {}
    for r in data:
        groups.setdefault(segment(r), []).append(int(r[field]))
    return {g: sum(v) / len(v) for g, v in groups.items()}


def parity(rate_by_group):
    return min(rate_by_group.values()) / max(rate_by_group.values())


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/decisions-2026-09.csv"
    data = rows(path)
    print(f"{path}: {len(data)} claims")
    for stage, field in STAGES.items():
        r = rates(data, field)
        ratio = parity(r)
        print(f"  {stage:20} " + "  ".join(f"{g} {v:.1%}" for g, v in sorted(r.items()))
              + f"   parity {ratio:.2f}{'  BELOW ' + str(FLOOR) if ratio < FLOOR else ''}")
    hours = [int(r["reported_hour"]) for r in data if segment(r) == "wilhelmsburg"]
    print(f"\nwilhelmsburg claims reported before 09:00: {sum(h < 9 for h in hours) / len(hours):.0%}"
          " (night shifts report after work; the intake prompt read that as 'late')")
