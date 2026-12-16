"""Part 4: a checkpoint in Cosmos DB after every step; importance-weighted pruning; resume from the latest."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.claims import evidence  # noqa: E402
from common.clients import CLAIM, MODEL, POLICY, checkpoints, openai  # noqa: E402

IMPORTANCE = {"system": 10, "user": 9, "final": 8, "tool": 4, "ack": 2}
PLAN = [
    "Confirm the insured, the premises and the policy period for this loss.",
    "State the coverage position for the fire under section 4.2 and check every exclusion in 4.5.",
    "Check condition 9 (fire-suppression servicing) against the adjuster report.",
    "Itemise the property damage from the adjuster report.",
    "Match each damage item to a quote; flag items without a quote.",
    "Compute the property-damage amount after the EUR 25,000 deductible.",
    "Compute business interruption for the repair option: weeks, waiting period, increased cost of working.",
    "Compute business interruption for the replace option.",
    "Compare repair and replace on cost and duration, including the repair-equivalent rule in section 7.",
    "List open questions for the adjuster.",
    "Recommend the reserve in EUR (property plus business interruption) with confidence 1-10.",
]


def prune(items, budget=60_000):
    """Keep the important items, under the token budget, in their original order."""
    kept, total = [], 0
    for item in sorted(items, key=lambda i: -IMPORTANCE[i["kind"]]):
        tokens = len(item["text"]) // 4
        if total + tokens <= budget:
            kept.append(item)
            total += tokens
    return sorted(kept, key=lambda i: i["seq"]), total


def checkpoint(step, response, items):
    pruned, tokens = prune(items)
    doc = {"id": f"{CLAIM}-{step:02d}", "sessionId": CLAIM, "type": "checkpoint", "step": step,
           "responseId": response.id, "items": pruned, "tokens": tokens,
           "summary": pruned[-1]["text"][:400] if pruned else "",
           "updatedAt": datetime.now(timezone.utc).isoformat(), "ttl": 60 * 60 * 24 * 30}
    checkpoints.upsert_item(doc)
    return doc


def latest():
    """The newest checkpoint for this claim, from any instance."""
    docs = checkpoints.query_items("SELECT TOP 1 * FROM c WHERE c.type = 'checkpoint' ORDER BY c.step DESC",
                                   partition_key=CLAIM)
    return next(iter(docs), None)


def assess(start=None, pause_s=3):
    """Run the plan from the step after the latest checkpoint; checkpoint after every step."""
    base = start or latest()
    items = list(base["items"]) if base else [{"seq": 0, "kind": "system", "text": evidence(CLAIM, POLICY)}]
    previous = base["responseId"] if base else None
    first = (base["step"] + 1) if base else 1
    print(f"{'resuming' if base else 'starting'} {CLAIM} at step {first} of {len(PLAN)}")
    for step in range(first, len(PLAN) + 1):
        prompt = f"Step {step} of {len(PLAN)}: {PLAN[step - 1]}"
        if previous is None:
            prompt = items[0]["text"] + "\n\n" + prompt
        response = openai.responses.create(model=MODEL, input=prompt, **({"previous_response_id": previous} if previous else {}))
        previous = response.id
        items.append({"seq": len(items), "kind": "user", "text": prompt})
        items.append({"seq": len(items), "kind": "final" if step == len(PLAN) else "tool", "text": response.output_text})
        doc = checkpoint(step, response, items)
        print(f"  step {step:2d} done, checkpoint {doc['id']} ({doc['tokens']} tokens kept)")
        time.sleep(pause_s)                       # long enough to press Ctrl+C
    print("\n" + items[-1]["text"])
    return items


if __name__ == "__main__":
    assess()
