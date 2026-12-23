"""Part 3: 400 synthetic claim cases from 20 base scenarios x 5 complexity x 2 personas x 2 adversarial conditions.
Run: python section-3/synthetic.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import itertools  # noqa: E402
import json  # noqa: E402
from collections import Counter  # noqa: E402

from common.util import load, write  # noqa: E402

S = load("scenarios.yaml")


def cases():
    n = 0
    for interaction, bases in S["base"].items():
        for base, cx, persona, adv in itertools.product(bases, S["complexity"], S["personas"], S["adversarial"]):
            n += 1
            yield {"case_id": f"SYN-{n:04d}", "interaction": interaction, "base": base, "complexity": cx["level"],
                   "persona": persona["id"], "adversarial": adv["id"],
                   "instructions": f"{base}; {cx['note']}; policyholder {persona.get('note', persona['id'])}"
                                   + (f"; {adv['note']}" if adv["id"] != "none" else ""),
                   "expected": {"completed": True, "escalate": cx["level"] >= 5 or adv["id"] == "injected"}}


if __name__ == "__main__":
    all_cases = list(cases())
    write("runs/synthetic-400.jsonl", "\n".join(json.dumps(c) for c in all_cases) + "\n")
    print(f"{len(all_cases)} cases written to runs/synthetic-400.jsonl")
    print("by interaction:", dict(Counter(c["interaction"] for c in all_cases)))
    print("expected escalations:", sum(c["expected"]["escalate"] for c in all_cases))
    print("example:", json.dumps(all_cases[150], indent=1))
