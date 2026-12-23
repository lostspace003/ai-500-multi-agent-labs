"""Part 6: session-bound recall, an audit record per read, an access report and an erasure with legal hold.
Run: python section-6/privacy.py   |   python section-6/privacy.py erase P-20177"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from uuid import uuid4  # noqa: E402

from common.clients import TODAY, read  # noqa: E402
from common.memory import container, items  # noqa: E402
from common.recall import recall  # noqa: E402

BOOK = {r["policyholder_id"]: r["broker"] or None for r in csv.DictReader(read("data/policyholders/index.csv").splitlines())}


@dataclass(frozen=True)
class Session:
    id: str
    policyholder: str          # set at identification, never by the model
    broker: str | None = None


def book(policyholder):
    return BOOK.get(policyholder)


def audit_read(session, memory_ids, purpose):
    container("audit").create_item({"id": str(uuid4()), "session": session.id, "policyholder_id": session.policyholder,
                                    "purpose": purpose, "memory_ids": memory_ids,
                                    "at": datetime.now(timezone.utc).isoformat(), "ttl": 315_360_000})   # ten years


def recall_memory(session, subject, today=TODAY):      # the tool body: the model passes a subject only
    if session.broker and book(session.policyholder) != session.broker:
        raise PermissionError(f"{session.policyholder} is outside the {session.broker} book")
    found = recall(session.policyholder, subject, today)
    audit_read(session, [m["id"] for m in found], purpose="recall")
    return found


def access_report(policyholder):
    reads = items(policyholder, "audit")
    sessions = {r["session"] for r in reads}
    per_memory = {}
    for r in reads:
        for mid in r["memory_ids"]:
            per_memory[mid] = per_memory.get(mid, 0) + 1
    return {"policyholder": policyholder, "reads": len(reads), "sessions": len(sessions),
            "most_read": sorted(per_memory.items(), key=lambda kv: -kv[1])[:5]}


def erase(policyholder):
    kept = []
    for name in ("memories", "archive"):                # every copy, not only the live store
        store = container(name)
        for m in items(policyholder, name):
            if m.get("legal_hold"):
                kept.append(m["id"])
                continue
            store.delete_item(m["id"], partition_key=policyholder)
    return kept


if __name__ == "__main__":
    if sys.argv[1:2] == ["erase"]:
        policyholder = sys.argv[2]
        before = len(items(policyholder)) + len(items(policyholder, "archive"))
        kept = erase(policyholder)
        print(f"erased {before - len(kept)} memories of {policyholder}; kept under legal hold: {kept}")
        print(access_report(policyholder))
        sys.exit(0)
    cases = [("Jonas asks how Larkspur will contact him", Session("S-0922-01", "P-10482"), "contact"),
             ("Jonas's session, asked about the other Petersen", Session("S-0922-02", "P-10482"), "what did the other Petersen say about his car"),
             ("Nordwest broker session opens P-10482", Session("S-0922-03", "P-10482", broker="nordwest"), "address")]
    for label, session, subject in cases:
        print(f"\n{label}  [session {session.id}, partition {session.policyholder}]")
        try:
            found = recall_memory(session, subject)
            print("  ", " | ".join(f"{m['id']} {m['subject']}" for m in found[:4]))
            print("   every result is in partition", {m["id"][:7] for m in found})
        except PermissionError as error:
            print("   DENIED:", error)
    print("\naccess report:", access_report("P-10482"))
