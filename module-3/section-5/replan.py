"""Part 5: new evidence arrives after step 3; the planner revises the plan, keeping the finished steps."""
import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-2"))
from azure.identity.aio import AzureCliCredential  # noqa: E402
from planner import build_planner, plan_for  # noqa: E402

from common.claims import _read  # noqa: E402
from common.clients import CLAIM, make_client  # noqa: E402
from common.specialists import build  # noqa: E402

ASBESTOS = _read("evidence", f"{CLAIM}-asbestos-report")   # the lab's survey, a PDF
inbox = {CLAIM: None}


async def replan(planner, plan, outputs, trigger):
    revised = await planner.run(f"Original plan: {json.dumps(plan)}\nFinished outputs: {json.dumps(outputs)}\n"
                                f"New evidence: {trigger}\nReturn the revised plan with every step marked keep, redo or new: keep a "
                                "step the evidence does not change, redo a finished step it changes, and add a new step for each "
                                "specialist the evidence now needs. Never drop a step; reserve_writer stays last.")
    return json.loads(revised.text)


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        planner, specialists = build_planner(client), build(client)
        plan = await plan_for(planner, CLAIM)
        outputs, replans, i, trail, tokens = {}, 0, 0, [], 0
        while i < len(plan["steps"]):
            if i == min(3, len(plan["steps"]) - 1) and replans == 0:
                inbox[CLAIM] = ASBESTOS                       # day two: the survey arrives (before the last step)
            trigger = inbox.pop(CLAIM, None); inbox[CLAIM] = None
            if trigger and replans < 2:
                plan = await replan(planner, plan, outputs, trigger)
                replans += 1
                i = next((k for k, s in enumerate(plan["steps"]) if s["mark"] != "keep"), len(plan["steps"]))
                diff = Counter(s["mark"] for s in plan["steps"])
                trail.append({"replan": replans, "trigger": "asbestos survey", "diff": dict(diff)})
                print(f"\nre-plan {replans}: {dict(diff)}; continuing at step {i + 1}")
            elif trigger:
                raise SystemExit("third re-plan: hold for the desk")
            if i >= len(plan["steps"]):
                break
            step = plan["steps"][i]
            if step["mark"] == "keep" and step["specialist"] in outputs:   # finished and kept: not run again
                i += 1
                continue
            result = await specialists[step["specialist"]].run(f"Claim {CLAIM}. {step['input']}\n\nContext: {json.dumps(outputs)}")
            outputs[step["specialist"]] = result.text
            usage = getattr(result, "usage_details", None)
            tokens += (usage or {}).get("total_token_count", 0) or 0
            print(f"step {i + 1} {step['specialist']} [{step['mark']}] done")
            i += 1
        print(f"\nre-plan cost: {tokens} tokens total; a restart would re-pay the first three steps.\n{list(outputs.values())[-1][:400]}")


if __name__ == "__main__":
    asyncio.run(main())
