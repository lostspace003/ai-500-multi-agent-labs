"""Part 3: a compact digest for the next agent, validated against the full context, with a fallback.
Run: python section-3/digest.py data/handoffs/CLM-77540.json"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
import re  # noqa: E402

from common.util import load, tokens  # noqa: E402

CRITICAL = ["claim", "policy", "tier", "deductible_eur", "approval"]


def digest(ctx):
    return {"claim": ctx["claim"], "tier": ctx["tier"], "policy": ctx["policy"], "peril": ctx["peril"],
            "findings": ctx["findings"], "deductible_eur": ctx["deductible_eur"],
            "exception": ctx["exception"], "approval": ctx["approval"]}


def amounts(text):
    return set(re.findall(r"EUR [\d,]+", text))


def validate(full, small):
    """Every critical field and every amount in the findings must survive; otherwise send the full context."""
    missing = [f for f in CRITICAL if small.get(f) != full.get(f)]
    lost = amounts(json.dumps(full["findings"])) - amounts(json.dumps(small.get("findings", {})))
    return missing, lost


if __name__ == "__main__":
    full = load(sys.argv[1] if len(sys.argv) > 1 else "data/handoffs/CLM-77540.json")
    small = digest(full)
    missing, lost = validate(full, small)
    print(f"full context {tokens(json.dumps(full)):,} tokens -> digest {tokens(json.dumps(small)):,} tokens")
    print("validator:", "OK, send the digest" if not (missing or lost) else f"FALLBACK to full context: {missing} {lost}")
    broken = {**small, "findings": {**small["findings"], "bi": "2 days of interruption"}}
    missing, lost = validate(full, broken)
    print("a digest that drops the BI amount:", "OK" if not (missing or lost) else f"FALLBACK, lost {sorted(lost)}")
