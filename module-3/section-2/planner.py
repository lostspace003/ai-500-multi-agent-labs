"""Part 2: a meta-agent planner that reads the registry and writes the plan as JSON; an executor runs it."""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common import claims  # noqa: E402
from common.clients import make_client  # noqa: E402
from common.executor import run_plan  # noqa: E402
from common.schemas import PLAN  # noqa: E402
from common.specialists import build  # noqa: E402

REGISTRY = json.loads((ROOT / "common" / "registry.json").read_text(encoding="utf-8"))
CATALOG = "\n".join(f"- {r['name']}: {r['capability']} ({r['latency_s']} s, {r['tokens']} tokens)" for r in REGISTRY)
INSTRUCTIONS = ("You plan claim assessments for Larkspur Mutual. Choose the fewest specialists that cover the claim: "
                "glass alone needs only policy_reader; damage to buildings or machinery needs damage_assessor; a stopped "
                "production line needs bi_analyst; a hazardous-materials survey adds hazmat_assessor; a plan "
                "of two or more steps ends with reserve_writer. "
                "Weigh, in order: capability, latency, cost, ambiguity (an unclear FNOL earns an extraction step first), "
                "risk (a first estimate or reserve over 50,000 EUR adds fraud_screener). Return JSON: steps[{specialist, input, "
                "expected_output, reason, est_s, est_tokens, mark='new'}], total_s, total_tokens.\nSpecialists:\n" + CATALOG)


def build_planner(client):
    return Agent(client=client, name="planner", instructions=INSTRUCTIONS, default_options={"response_format": PLAN})


async def plan_for(planner, claim):
    return json.loads((await planner.run(claims.get_fnol(claim))).text)


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        planner, specialists = build_planner(client), build(client)
        for claim in sys.argv[1:] or ("CLM-77460", "CLM-77412"):   # e.g. planner.py CLM-77460
            plan = await plan_for(planner, claim)
            print(f"\n== {claim}: {len(plan['steps'])} step(s), estimate {plan['total_s']} s / {plan['total_tokens']} tokens")
            print(json.dumps(plan, indent=2))
            outputs, row = await run_plan(plan, specialists, claim)
            print(f"actual {row['seconds']} s / {row['tokens']} tokens\n{list(outputs.values())[-1][:400]}")


if __name__ == "__main__":
    asyncio.run(main())
