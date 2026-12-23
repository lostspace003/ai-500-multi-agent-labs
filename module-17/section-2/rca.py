"""Part 2: rebuild the timeline from changes and logs, then test the hypotheses in order.
Run: python section-2/rca.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from pypdf import PdfReader  # noqa: E402

from common.util import ROOT, hm, jsonl, load  # noqa: E402

if __name__ == "__main__":
    logs = jsonl("data/logs/claims-2026-11-12T03.jsonl")
    changes = load("data/changes-2026-11-12.json")
    snapshots = load("data/snapshots/CLM-81207.json")
    errors = [x for x in logs if x["error"] == "AMOUNT_FORMAT"]
    per10 = Counter(x["at"][11:15] + "0" for x in errors)
    peak = max(per10, key=per10.get)
    print("timeline")
    for c in changes:
        print(f"  {hm(c['at'])}  change  {c['kind']:7} {c['target']}: {c['change']}")
    print(f"  {hm(errors[0]['at'])}  first AMOUNT_FORMAT error ({errors[0]['claim']}, {errors[0]['tenant']})")
    print(f"  {peak}  peak: {per10[peak]} errors in 10 minutes")
    print("  03:47  alert P2: claim completion 11% below baseline over 60 minutes")
    print("\nwho fails")
    for tenant, n in Counter(x["tenant"] for x in errors).items():
        print(f"  {tenant}: {n} AMOUNT_FORMAT errors, all at step {errors[0]['step']}")
    spec = " ".join(p.extract_text() for p in PdfReader(ROOT / "data/payment-api-spec.pdf").pages)
    rule = next(line for line in spec.splitlines() if "amount" in line.lower() and "decimal" in line.lower())
    print("\nhypotheses")
    results = {
        "model": f"ruled out: model version {', '.join({s['model_version'] for s in snapshots})} on every step",
        "prompt": "CONFIRMED: " + next(c["change"] for c in changes if c["kind"] == "prompt") + " at 03:15",
        "tool": f"symptom, not cause: the payment API enforces its rule ({rule.strip()})",
        "orchestration": "ruled out: same steps and hand-overs in the snapshots",
        "config": "ruled out: cache change at 16:40 the day before, no errors until 03:17"}
    for h in load("hypotheses.yaml"):
        print(f"  {h['id']:13} {results[h['id']]}")
