"""Part 5: the regression gate: block when task completion drops > 2 points or any interaction type > 5 points.
Run: python section-5/gate.py data/results/eval-2.5.0.csv"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from common.util import read, rows  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[1] / "section-1"))
from metrics import by_interaction, system  # noqa: E402

SYSTEM_DROP, TYPE_DROP = 0.02, 0.05


def gate(baseline, data):
    s, by = system(data), by_interaction(data)
    failed = []
    if baseline["system"]["task_completion"] - s["task_completion"] > SYSTEM_DROP:
        failed.append(f"task completion {s['task_completion']:.1%} vs {baseline['system']['task_completion']:.1%}")
    for t, base in baseline["interaction"].items():
        if base - by.get(t, 0) > TYPE_DROP:
            failed.append(f"{t} {by.get(t, 0):.1%} vs {base:.1%}")
    return s, by, failed


if __name__ == "__main__":
    baseline = json.loads(read("baseline.json"))
    data = rows(sys.argv[1] if len(sys.argv) > 1 else "data/results/eval-2.5.0.csv")
    s, by, failed = gate(baseline, data)
    print(f"candidate {data[0]['version']} against baseline {baseline['version']}")
    print(f"  task completion {s['task_completion']:.1%} (baseline {baseline['system']['task_completion']:.1%})")
    for t in baseline["interaction"]:
        print(f"  {t:10} {by[t]:.1%} (baseline {baseline['interaction'][t]:.1%})")
    print("BLOCK: " + "; ".join(failed) if failed else "PASS")
    sys.exit(1 if failed else 0)
