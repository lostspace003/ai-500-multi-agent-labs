"""Part 3: hub-and-spoke. The coordinator calls the specialists as tools; three rules; a budget."""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-1"))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402
from specialists import build_specialists  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402

COORDINATOR = ("You run Larkspur's complex claims desk. Call each specialist tool once. Synthesize their answers "
               "into one assessment with a reserve in EUR. Never recompute a specialist's figure; report a "
               "disagreement instead. If data is missing, ask once, then hold the claim with the question.")
DESCRIPTIONS = {"coverage": "Coverage position and deductible", "damage": "Damage items matched to quotes",
                "bi": "Business-interruption figures per scenario", "fraud": "Fraud red flags with evidence"}


def build_coordinator(client):
    specialists = build_specialists(client)
    return Agent(client=client, name="claims_coordinator", instructions=COORDINATOR,
                 tools=[agent.as_tool(name=name, description=DESCRIPTIONS[name]) for name, agent in specialists.items()])


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        client.function_invocation_configuration["max_function_calls"] = 12      # the budget, enforced by the framework:
        client.function_invocation_configuration["max_duration_seconds"] = 60.0  # at the cap, tools stop and it must answer
        coordinator = build_coordinator(client)
        result = await asyncio.wait_for(coordinator.run(f"Assess claim {CLAIM} under policy {POLICY}."), timeout=60)
        calls = [c for m in result.messages for c in m.contents if getattr(c, "type", "") == "function_call"]
        print("specialists called:", [c.name for c in calls])
        assert len(calls) <= 12, "tool-call cap reached: a signal, not a success"
        print("\n" + result.text)


if __name__ == "__main__":
    asyncio.run(main())
