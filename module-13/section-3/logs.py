"""Part 3: structured log records: required fields, hashed sessions, no personal data.
Run: python section-3/logs.py data/logs/2026-11-03.jsonl"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import hashlib  # noqa: E402
import re  # noqa: E402

from common.util import jsonl  # noqa: E402

REQUIRED = ["ts", "level", "trace_id", "span_id", "agent", "version", "session", "tenant_tier", "operation",
            "model", "input_tokens", "output_tokens", "latency_ms", "status"]
HASHED = re.compile(r"^sha256:[0-9a-f]{16}$")


def session_hash(session_id, salt="larkspur-2026"):
    return "sha256:" + hashlib.sha256((salt + session_id).encode()).hexdigest()[:16]


def problems(record):
    found = [f"missing {f}" for f in REQUIRED if record.get(f) in (None, "")]
    if record.get("session") and not HASHED.match(record["session"]):
        found.append("session not hashed")
    if record.get("status") == "error" and not record.get("error_code"):
        found.append("error without error_code")
    return found


if __name__ == "__main__":
    records = jsonl(sys.argv[1] if len(sys.argv) > 1 else "data/logs/2026-11-03.jsonl")
    bad = 0
    for r in records:
        p = problems(r)
        if p:
            bad += 1
            print(f"{r['ts']} {r['agent']:20} {', '.join(p)}")
    print(f"\n{len(records)} records, {bad} with problems")
    print("session_hash('S-0922-01') ->", session_hash("S-0922-01"))
