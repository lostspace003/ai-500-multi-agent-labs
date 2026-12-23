"""Part 1: the generalist, for comparison. One agent, every tool, a long prompt."""
import asyncio
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402
from common.tools import ASSESSOR_TOOLS  # noqa: E402

LONG_PROMPT = ("You are Larkspur Mutual's claims assessor. " + " ".join([
    "Read the policy and state the coverage position with the section and the deductible; check every exclusion.",
    "Itemise the damage from the adjuster report and match each item to a quote; flag items without a quote.",
    "Compute business interruption per scenario with the 72-hour waiting period and increased cost of working.",
    "Screen for fraud red flags with evidence.",
    "Compare repair and replace; recommend a reserve in EUR; list open questions."] * 3))   # it grows...


async def main():
    async with AzureCliCredential() as credential:
        agent = Agent(client=make_client(credential), name="generalist", instructions=LONG_PROMPT, tools=ASSESSOR_TOOLS)
        started = time.monotonic()
        result = await agent.run(f"Assess claim {CLAIM} under policy {POLICY}.")
        print(result.text)
        print(f"\nprompt: {len(LONG_PROMPT)} characters · {time.monotonic() - started:.1f} s · "
              f"fraud mentioned: {'fraud' in result.text.lower()}")


if __name__ == "__main__":
    asyncio.run(main())
