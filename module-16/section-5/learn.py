"""Part 5: reviewer rejections become labelled regression cases for the Module 14 gate.
Run: python section-5/learn.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
from collections import Counter  # noqa: E402

from common.util import jsonl, load, rows, write  # noqa: E402

TAX = load("taxonomy.yaml")

if __name__ == "__main__":
    rejected = jsonl("data/feedback/rejections-2026-11.jsonl")
    print(f"{len(rejected)} rejections in November")
    for code, n in Counter(r["reason_code"] for r in rejected).most_common():
        print(f"  {TAX['reasons'][code]['label']:34} {n:>3}  -> {TAX['reasons'][code]['agent']}")
    cases = [{"case_id": f"REG-{r['approval_id']}", "claim": r["claim"], "trace_id": r["trace_id"],
              "interaction": r["interaction"], "agent": TAX["reasons"][r["reason_code"]]["agent"],
              "expected": {"decision": "reject", "reason": r["reason_code"], "note": r["comment"]}}
             for r in rejected if TAX["reasons"][r["reason_code"]]["agent"]][: TAX["regression_per_month"]]
    write("runs/regression-2026-11.jsonl", "\n".join(json.dumps(c) for c in cases) + "\n")
    print(f"{len(cases)} regression cases -> runs/regression-2026-11.jsonl (added to the gate set)")
    print("rejection rate:", "  ".join(f"{m['month']} {int(m['rejected']) / int(m['reviewed']):.0%}"
                                       for m in rows("data/feedback/rejection-rate.csv")))
