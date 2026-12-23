"""Part 4: the tenant on every read, refusals as audit events, more than 10 per pair per hour is an incident.
Run: python section-4/boundary.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.util import jsonl, now  # noqa: E402

THRESHOLD = 10
EVENTS = []


def emit(event):
    EVENTS.append(event)


def read_claim(context, store, claim_id):
    record = store[claim_id]
    if record["tenant"] != context["tenant"]:
        emit({"type": "boundary_violation", "agent": context["agent"], "active": context["tenant"],
              "requested": record["tenant"], "resource": claim_id, "at": now()})
        raise PermissionError("record outside the active tenant")
    return record


def hourly(events):
    counts = Counter()
    for e in events:
        if e["type"] == "boundary_violation":
            counts[(e["active"], e["agent"], e["at"][:13])] += 1
    return counts


def incidents(events):
    return [{"tenant": t, "agent": a, "hour": h, "violations": n}
            for (t, a, h), n in sorted(hourly(events).items()) if n > THRESHOLD]


if __name__ == "__main__":
    store = {"CLM-77412": {"tenant": "hansa", "insured": "Vantor Manufacturing GmbH"}}
    try:
        read_claim({"tenant": "nordwest", "agent": "claims-intake"}, store, "CLM-77412")
    except PermissionError as error:
        print("live check:", error, "->", EVENTS[-1]["type"])
    events = jsonl("data/audit/2026-10-20.jsonl")
    print(f"\n{len(events)} audit events on 2026-10-20")
    for (t, a, h), n in sorted(hourly(events).items()):
        print(f"  {h}:00  {t:9} {a:18} {n:3} violations{'   INCIDENT' if n > THRESHOLD else ''}")
    print("\nincidents:", incidents(events))
