"""Part 1: layered success metrics: system, interaction type, then the agents behind the failures.
Run: python section-1/metrics.py data/results/eval-2.4.0.csv"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter, defaultdict  # noqa: E402
from statistics import mean  # noqa: E402

from common.util import rows  # noqa: E402


def system(data):
    return {"task_completion": mean(int(r["completed"]) for r in data),
            "goal_achievement": mean(float(r["goal_score"]) for r in data),
            "journey_coherence": mean(float(r["coherence"]) for r in data),
            "resolution": mean(int(r["resolved"]) for r in data),
            "reopen": mean(int(r["reopened"]) for r in data),
            "escalation": mean(int(r["escalated"]) for r in data)}


def by_interaction(data):
    groups = defaultdict(list)
    for r in data:
        groups[r["interaction"]].append(int(r["completed"]))
    return {k: mean(v) for k, v in groups.items()}


def failing_agents(data, interaction):
    return Counter(r["failing_agent"] for r in data if r["interaction"] == interaction and r["completed"] == "0")


if __name__ == "__main__":
    data = rows(sys.argv[1] if len(sys.argv) > 1 else "data/results/eval-2.4.0.csv")
    s = system(data)
    print(f"SYSTEM ({len(data)} claims)")
    for k, v in s.items():
        print(f"  {k:18} {v:.1%}" if v <= 1 else f"  {k:18} {v:.1f} / 10")
    print("\nINTERACTION TYPE (task completion)")
    by = by_interaction(data)
    for k, v in sorted(by.items(), key=lambda kv: kv[1]):
        print(f"  {k:10} {v:.1%}")
    worst = min(by, key=by.get)
    print(f"\nAGENTS behind failed {worst} claims:", dict(failing_agents(data, worst)))
