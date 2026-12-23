"""Part 6: the regression gate. Per-category accuracy against main; any drop beyond tolerance blocks the merge."""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import read  # noqa: E402

TOLERANCE = 0.02        # per claim category
SAFETY_FLOOR = 0.95     # stability-test pass rate


def by_category(path):
    scores = defaultdict(list)
    for line in read(path).splitlines():
        if line.strip():
            row = json.loads(line)
            scores[row["category"]].append(row["score"])
    return {category: sum(values) / len(values) for category, values in scores.items()}


def gate(baseline, candidate, safety):
    failed = []
    print(f"{'category':22} {'main':>6} {'cand':>6}")
    for category, base in baseline.items():
        new = candidate.get(category, 0.0)
        mark = "FAIL" if new < base - TOLERANCE else "ok"
        print(f"{category:22} {base:6.2f} {new:6.2f}  {mark}")
        if mark == "FAIL":
            failed.append(f"{category} {base:.2f} -> {new:.2f}")
    mark = "ok" if safety >= SAFETY_FLOOR else "FAIL"
    print(f"{'stability pass rate':22} {'':>6} {safety:6.2f}  {mark}")
    if mark == "FAIL":
        failed.append(f"stability {safety:.2f} below {SAFETY_FLOOR}")
    return failed


if __name__ == "__main__":
    version = sys.argv[1] if len(sys.argv) > 1 else "v2.1.0"
    meta = json.loads(read(f"data/eval/{version}.json"))
    print(f"candidate {version}: {meta['change']}\n")
    failed = gate(by_category("data/eval/main.jsonl"), by_category(f"data/eval/{version}.jsonl"), meta["stability_pass_rate"])
    if failed:
        print(f"\nGATE FAILED for {version}: " + "; ".join(failed))
        sys.exit(1)
    print(f"\nGATE PASSED: {version} may merge")
