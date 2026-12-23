"""Recall ranked by similarity, recency and importance; critical memories pinned; contradictions superseded."""
import json
from datetime import date

from .clients import respond
from .memory import container, search

HALF_LIFE = {"preference": 180, "history": 365, "fact": 730}
W_SIM, W_RECENCY, W_IMPORTANCE = 0.6, 0.25, 0.15


class NeedsReview(Exception):
    pass


def recency(memory, today):
    if memory["type"] == "critical":
        return 1.0                               # never decays
    age = (today - date.fromisoformat(memory["observed_at"])).days
    return 0.5 ** (max(age, 0) / HALF_LIFE[memory["type"]])


def score(memory, today):
    return (W_SIM * memory["similarity"] + W_RECENCY * recency(memory, today)
            + W_IMPORTANCE * memory["importance"] / 10)


def recall(policyholder, question, today, k=8):
    found = search(policyholder, question, k=20)
    critical = [m for m in found if m["type"] == "critical"]
    rest = sorted((m for m in found if m["type"] != "critical"), key=lambda m: score(m, today), reverse=True)
    return critical + rest[:max(k - len(critical), 0)]


CONFLICT = {"name": "conflict", "schema": {"type": "object", "additionalProperties": False,
            "required": ["conflict", "reason"], "properties": {"conflict": {"type": "boolean"}, "reason": {"type": "string"}}}}
JUDGE = ("Two memories about one insurance policyholder, on the same subject. Does the newer one make the older one "
         "no longer true? Answer conflict true or false and one short reason.")


def conflicts(old, new):
    pair = f"Older ({old['observed_at']}): {old['text']}\nNewer ({new['observed_at']}): {new['text']}"
    return json.loads(respond(JUDGE, pair, schema=CONFLICT))


def supersede(old, new):
    if old["type"] == "critical":
        raise NeedsReview(f"{old['id']} is critical; {new['id']} needs a person to decide")
    stored = next(i for i in _partition(old) if i["id"] == old["id"])
    stored.update(status="superseded", superseded_by=new["id"])
    container().upsert_item(stored)


def _partition(memory):
    from .memory import items
    return items(memory["policyholder_id"])
