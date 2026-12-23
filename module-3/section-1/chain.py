"""Part 1: a prompt chain, extract -> check -> write, with a schema between the steps."""
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from agent_framework import Agent  # noqa: E402
from agent_framework.orchestrations import SequentialBuilder  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402
from common.schemas import FACTS, POSITION  # noqa: E402
from common.tools import get_fnol, get_policy, get_repair_quotes  # noqa: E402


async def main(claim=CLAIM, policy=POLICY):
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        extract = Agent(client=client, name="extract", tools=[get_fnol], default_options={"response_format": FACTS},
                        instructions="Return the claim facts as JSON: insured, peril, location, loss_date, first_estimate_eur.")
        check = Agent(client=client, name="check", tools=[get_policy], default_options={"response_format": POSITION},
                      instructions="Always call get_policy first with the policy number from the request; never answer from memory. "
                                   "Then state the coverage position as JSON: covered, section, deductible_eur, exclusions.")
        write = Agent(client=client, name="write", tools=[get_repair_quotes],
                      instructions="Write the reserve note for the claims desk in three lines: the coverage position with the policy "
                                   "section, the deductible, and reserve_eur from the repair quotes (the first estimate when there are none).")
        chain = SequentialBuilder(participants=[extract, check, write], output_from=[extract, check, write]).build()
        result = await chain.run(f"Claim {claim}, policy {policy}.")
        for step, response in zip(("extract", "check", "write"), result.get_outputs()):
            print(f"\n[{step}] {response.messages[-1].text}")


if __name__ == "__main__":
    args = sys.argv[1:]
    asyncio.run(main(*args) if args else main())
