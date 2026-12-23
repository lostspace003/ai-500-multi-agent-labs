"""Part 3: the five-section constitution, tested first. Stability tests run against every prompt version."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import assess, prompt, read  # noqa: E402

TESTS = json.loads(read("tests/stability_tests.json"))


def run(instructions, test):
    out = assess(instructions, test["input"]).output_text.lower().replace(chr(8217), "'")  # curly apostrophe
    found = [p for p in test["expected_patterns"] if p.lower() in out]
    return {"id": test["id"], "kind": test["kind"], "passed": len(found) == len(test["expected_patterns"]),
            "missing": sorted(set(test["expected_patterns"]) - set(found)), "output": out[:160]}


def suite(version):
    results = [run(prompt(version), test) for test in TESTS]
    rate = sum(r["passed"] for r in results) / len(results)
    print(f"\n{version}: {rate:.0%} of {len(results)} stability tests passed")
    for r in results:
        if not r["passed"]:
            print(f"  FAILED {r['id']} ({r['kind']}) missing {r['missing']}\n         got: {r['output']!r}")
    return rate


if __name__ == "__main__":
    for version in sys.argv[1:] or ["v1.0.0", "v1.1.0"]:
        suite(version)
