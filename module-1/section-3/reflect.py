"""Part 3: plan, then act; critique, then revise. A reasoning trace for every reserve."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.claims import evidence  # noqa: E402
from common.clients import CLAIM, CRITIC, MODEL, POLICY, openai, runs  # noqa: E402
from common.schemas import STEPS, TRACE  # noqa: E402

DRAFTER = MODEL          # gpt-5.4-mini
MAX_CYCLES, TARGET = 2, 8
EVIDENCE = evidence(CLAIM, POLICY)

# 1. Plan, then act (chained with previous_response_id)
plan = openai.responses.create(model=DRAFTER, text=STEPS,
    input=[{"role": "user", "content": f"{EVIDENCE}\n\nList the assessment steps for {CLAIM} as JSON."}])
print("plan:", json.loads(plan.output_text)["steps"])
draft = openai.responses.create(model=DRAFTER, text=TRACE, previous_response_id=plan.id,
    input="Follow the plan. Return the reserve trace: coverage position, reserve in EUR after deductibles, "
          "reasoning steps, confidence 1-10, revision_notes='initial draft'.")
trace = json.loads(draft.output_text)
print(f"draft: EUR {trace['reserve_eur']:,.0f}, confidence {trace['confidence']}")

# 2. Act, then reflect: a domain-specific critic, at most MAX_CYCLES times, stop at TARGET
cycles = 0
for cycle in range(MAX_CYCLES):
    if trace["confidence"] >= TARGET:
        break
    critique = openai.responses.create(model=CRITIC, previous_response_id=draft.id,
        input="You are the senior adjuster. Check this reserve against the policy: section 4.2 fire, 4.5 exclusions, "
              "5 deductibles, 7 business interruption (72-hour waiting period, increased cost of working). "
              f"List concrete errors and omissions.\n\n{draft.output_text}")
    print(f"critique {cycle + 1}:", critique.output_text[:300].replace("\n", " "))
    draft = openai.responses.create(model=DRAFTER, text=TRACE, previous_response_id=critique.id,
        input="Revise the trace. Explain what changed in revision_notes.")
    trace = json.loads(draft.output_text)
    cycles += 1
    print(f"revised: EUR {trace['reserve_eur']:,.0f}, confidence {trace['confidence']}")

# 3. The trace is the audit record
runs.upsert_item({**trace, "id": draft.id, "sessionId": CLAIM, "type": "trace", "cycles": cycles,
                  "drafter": DRAFTER, "critic": CRITIC})
print("\nrecommendation:", trace["recommendation"])
print("revision notes:", trace["revision_notes"])
