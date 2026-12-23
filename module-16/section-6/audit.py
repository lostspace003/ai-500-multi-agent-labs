"""Part 6: build the audit record for an approved policy exception and check it has every field its class needs.
Run: python section-6/audit.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from pypdf import PdfReader  # noqa: E402

from common.util import ROOT, load, sha256, write  # noqa: E402

A = load("audit.yaml")["classes"]


def check(record, cls):
    return [f for f in A[cls]["fields"] if record.get(f) in (None, "", [])]


if __name__ == "__main__":
    state = load("runs/checkpoints/APR-0412.json")        # written in Part 2
    letter = "data/evidence/CLM-77555-hospital-letter.pdf"
    record = {
        "decision_id": state["approval_id"], "class": "exception", "claim": state["action"]["claim"],
        "action": state["action"]["action"], "amount_eur": float(state["action"]["amount_eur"]),
        "decided_by": "person", "reviewer": state.get("reviewer"), "decided_at": state.get("decided_at"),
        "requested_at": "2026-11-18T09:12:00Z", "sla_hours": 4, "trace_id": "trace-clm-77555",
        "exception": "late notice: reported 42 days after the event, wording requires 30",
        "wording_clause": "VM-3310 8.1 Notice of loss",
        "evidence": [{"file": letter, "sha256": sha256(letter), "pages": len(PdfReader(ROOT / letter).pages)}],
        "agent_versions": {"coverage-specialist": "2.1.0", "claims-assessor": "2.4.0"},
        "retention_years": A["exception"]["retention_years"]}
    missing = check(record, "exception")
    write("runs/audit/APR-0412.json", json.dumps(record, indent=1))
    print("audit record runs/audit/APR-0412.json, class exception, kept", record["retention_years"], "years")
    print("missing fields:", missing or "none")
    without = {**record, "reviewer": None, "evidence": []}
    print("the same record without reviewer and evidence: missing", check(without, "exception"))
