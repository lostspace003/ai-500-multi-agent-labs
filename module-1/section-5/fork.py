"""Part 5: fork two scenarios from Friday's checkpoint; same parent, own assumptions; run in the background."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-4"))
from checkpoints import latest  # noqa: E402

from common.clients import CLAIM, MODEL, checkpoints, openai  # noqa: E402
from common.schemas import TRACE  # noqa: E402

base = latest()                                   # Friday's checkpoint
if base is None:
    raise SystemExit("No checkpoint yet: run section-4/checkpoints.py first")
print(f"forking from {base['id']} (step {base['step']}, response {base['responseId']})")
SCENARIOS = {"repair": "Assume the line is repaired in place (about 6 weeks).",
             "replace": "Assume the line is replaced with a new unit of the same specification (about 9 weeks)."}


def fork(name, assumption):
    return openai.responses.create(model=MODEL, background=True, text=TRACE,
        previous_response_id=base["responseId"],
        input=f"{assumption} Give the reserve trace for {CLAIM} under this scenario.")


branches = {name: fork(name, assumption) for name, assumption in SCENARIOS.items()}
while any(r.status in ("queued", "in_progress") for r in branches.values()):
    time.sleep(2)
    branches = {name: openai.responses.retrieve(r.id) for name, r in branches.items()}

for name, response in branches.items():
    trace = json.loads(response.output_text)
    checkpoints.upsert_item({"id": f"{CLAIM}-fork-{name}", "sessionId": CLAIM, "type": "fork",
                             "parent": base["id"], "responseId": response.id,
                             "reserve_eur": trace["reserve_eur"], "confidence": trace["confidence"],
                             "recommendation": trace["recommendation"], "ttl": 60 * 60 * 24 * 30})
    print(f"{name:8s} EUR {trace['reserve_eur']:,.0f}  confidence {trace['confidence']}  {trace['recommendation'][:120]}")
