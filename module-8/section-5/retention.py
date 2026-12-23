"""Part 5: the lifecycle as of a date: pruned, consolidated, archived, deleted, kept; TTL per item.
Run: python section-5/retention.py P-10482 --as-of 2028-06-01 [--apply]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import argparse  # noqa: E402
import json  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from datetime import date, timedelta  # noqa: E402

from common.clients import respond  # noqa: E402
from common.memory import container, items, remember  # noqa: E402

SUMMARY = {"name": "summary", "schema": {"type": "object", "additionalProperties": False, "required": ["text", "ids"],
           "properties": {"text": {"type": "string"}, "ids": {"type": "array", "items": {"type": "string"}}}}}
CONSOLIDATE = ("Summarise these memories about one policyholder from one year in at most three sentences. "
               "Keep claim numbers, amounts and dates. Return the ids you used.")


def stage(m, today):
    if m["type"] == "critical":
        return "active"                          # outside the clock
    age = (today - date.fromisoformat(m["observed_at"])).days
    if m["importance"] <= 2 and age > 90:
        return "pruned"
    if age > 3650 and not m.get("legal_hold"):
        return "deleted"
    if age > 730 or m["status"] == "superseded":
        return "archived"
    if age > 365 and m["type"] in ("history", "episodic"):
        return "consolidated"
    return "active"


def consolidate(policyholder, year, memories):
    sources = "\n".join(f"{m['id']}: {m['text']}" for m in memories)
    summary = json.loads(respond(CONSOLIDATE, sources, schema=SUMMARY))
    return {"id": f"{policyholder}-{year}-summary", "policyholder_id": policyholder, "type": "history",
            "subject": "sessions", "text": summary["text"], "sources": summary["ids"],
            "importance": max(m["importance"] for m in memories), "observed_at": f"{year}-12-31",
            "source": "consolidation", "status": "active", "superseded_by": None}


def ttl(m, today):
    if m["type"] == "critical" or m.get("legal_hold"):
        return -1
    end = date.fromisoformat(m["observed_at"]) + timedelta(days=3650)
    return max((end - today).days, 1) * 86_400


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policyholder", nargs="?", default="P-10482")
    parser.add_argument("--as-of", default="2028-06-01")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    today = date.fromisoformat(args.as_of)
    memories = [m for m in items(args.policyholder) if m.get("source") != "consolidation"]
    stages = {m["id"]: stage(m, today) for m in memories}
    for m in sorted(memories, key=lambda m: m["observed_at"]):
        print(f"  {m['id']}  {m['observed_at']}  {m['type']:10} {m['subject']:14} {stages[m['id']]:12} ttl {ttl(m, today)}")
    print("\n", dict(Counter(stages.values())))
    by_year = defaultdict(list)
    for m in memories:
        if stages[m["id"]] == "consolidated":
            by_year[m["observed_at"][:4]].append(m)
    summaries = [consolidate(args.policyholder, year, group) for year, group in by_year.items() if len(group) >= 2]
    for s in summaries:
        print(f"\nconsolidated {s['id']} from {', '.join(s['sources'])}:\n  {s['text']}")
    if args.apply:
        store, archive = container(), container("archive")
        for m in memories:
            st = stages[m["id"]]
            if st in ("archived", "consolidated"):
                archive.upsert_item({k: v for k, v in m.items() if k != "embedding"} | {"ttl": ttl(m, today)})
            if st in ("archived", "consolidated", "pruned", "deleted"):
                store.delete_item(m["id"], partition_key=args.policyholder)
            else:
                store.upsert_item({**m, "ttl": ttl(m, today)})
        for s in summaries:                      # the summary takes its sources' place in recall
            remember({**s, "ttl": ttl(s, today)})
        print("\napplied: archive written, store updated")
