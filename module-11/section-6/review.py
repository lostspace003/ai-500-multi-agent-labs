"""Part 6: the monthly review pack, and an accountability record for the change it approves.
Run: python section-6/review.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
from collections import Counter  # noqa: E402
from statistics import mean  # noqa: E402

import yaml  # noqa: E402

from common.util import ROOT, read, rows, write  # noqa: E402

sys.path.append(str(ROOT / "section-2"))
from fairness import gate, metrics  # noqa: E402

GOV = yaml.safe_load(read("governance.yaml"))


def pack(sample, before, after):
    verdicts = Counter(r["verdict"] for r in sample)
    board = ", ".join(f"{b['member']} ({b['role']})" for b in GOV["board"])
    lines = ["# Responsible AI review · October 2026", "", f"Board: {board}", "",
             "## Sampled decisions", f"{len(sample)} reviewed: " + ", ".join(f"{k} {v}" for k, v in verdicts.items()),
             f"Mean explanation score: {mean(int(r['explanation_score']) for r in sample):.1f} of 5", "",
             "## Bias indicators (fraud flag, Wilhelmsburg against other districts)",
             f"September: parity {before['parity']:.2f}, false-positive gap {before['fpr_gap']:.3f}: {'; '.join(gate(before)) or 'pass'}",
             f"October:   parity {after['parity']:.2f}, false-positive gap {after['fpr_gap']:.3f}: {'; '.join(gate(after)) or 'pass'}", "",
             "## Decision", "Keep the October intake rule (late = more than 7 days after the loss)."]
    return "\n".join(lines) + "\n"


def accountability(change, decision):
    raci = GOV["raci"][change]
    member = {b["role"]: b["member"] for b in GOV["board"]}
    return {"change": change, "decision": decision,
            "recommended_by": member[raci["recommends"]], "reviewed_by": member[raci["reviews"]],
            "approved_by": member[raci["approves"]], "informed": raci["informed"], "date": "2026-11-03"}


if __name__ == "__main__":
    text = pack(rows("data/review/2026-10-sample.csv"), metrics(rows("data/decisions-2026-09.csv")),
                metrics(rows("data/decisions-2026-10.csv")))
    write("runs/review-2026-10.md", text)
    print(text)
    record = accountability("fraud_rule_change", "intake late flag: delay > 7 days only; hour of report not used")
    write("runs/accountability.jsonl", json.dumps(record) + "\n")
    print("accountability:", record)
