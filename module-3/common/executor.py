"""Runs a plan step by step, passing outputs forward; records handoffs and tokens for the metrics."""
import json
import time


async def run_plan(plan, specialists, claim, trail=None):
    outputs, started, tokens, handoffs, ok = {}, time.monotonic(), 0, 0, 0
    for step in plan["steps"]:
        agent = specialists[step["specialist"]]
        if outputs:
            handoffs += 1
            ok += 1                                   # Part 4 adds validation here
        result = await agent.run(f"Claim {claim}. {step['input']}\n\nContext so far: {json.dumps(outputs)}")
        outputs[step["specialist"]] = result.text
        usage = getattr(result, "usage_details", None)
        tokens += (usage or {}).get("total_token_count", 0) or 0
    row = {"claim": claim, "steps_planned": len(plan["steps"]), "steps_run": len(outputs), "handoffs": handoffs,
           "handoffs_ok": ok, "tokens": tokens, "seconds": round(time.monotonic() - started, 1)}
    if trail is not None:
        trail.append(row)
    return outputs, row
