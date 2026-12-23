"""Part 4: freeze the production gold baseline from an evaluation run.
Run: python section-4/baseline.py data/results/eval-2.4.0.csv"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from common.util import rows, write  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[1] / "section-1"))
from metrics import by_interaction, system  # noqa: E402

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/results/eval-2.4.0.csv"
    data = rows(path)
    baseline = {"version": data[0]["version"], "cases": len(data), "system": system(data), "interaction": by_interaction(data)}
    write("baseline.json", json.dumps(baseline, indent=1))
    print(json.dumps(baseline, indent=1))
