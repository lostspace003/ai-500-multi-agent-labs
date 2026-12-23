"""Part 1: four specialists, each with narrow instructions and only the tools it needs."""
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402
from common.tools import (get_adjuster_report, get_business_interruption, get_fnol,  # noqa: E402
                          get_policy, get_repair_quotes)


def build_specialists(client):
    coverage = Agent(client=client, name="coverage", tools=[get_policy, get_fnol],
                     instructions="State the coverage position with the policy section that applies and the "
                                  "deductible. Check every exclusion. Nothing else.")
    damage = Agent(client=client, name="damage", tools=[get_adjuster_report, get_repair_quotes],
                   instructions="Itemise the physical damage from the adjuster report and match each item to a "
                                "quote. Flag items without a quote. Give one EUR total per scenario.")
    bi = Agent(client=client, name="business_interruption", tools=[get_business_interruption, get_adjuster_report],
               instructions="Weeks of interruption per scenario, the 72-hour waiting period, increased cost of "
                            "working. Give one EUR figure per scenario.")
    fraud = Agent(client=client, name="fraud", tools=[get_fnol, get_adjuster_report],
                  instructions="List fraud red flags only, each with its evidence. Say 'none' when there are none.")
    return {"coverage": coverage, "damage": damage, "bi": bi, "fraud": fraud}


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        for name, specialist in build_specialists(client).items():
            result = await specialist.run(f"Claim {CLAIM}, policy {POLICY}.")
            print(f"\n[{name}] {result.text}")


if __name__ == "__main__":
    asyncio.run(main())
