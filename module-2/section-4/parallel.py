"""Part 4: four evidence sources in parallel; semaphore, timeouts, a 3-of-4 quorum; then the hub and the gate."""
import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
for part in ("section-2", "section-3"):
    sys.path.append(str(ROOT / part))
from agent_framework import Agent, tool  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402
from hub import build_coordinator  # noqa: E402
from supervisor import build_supervisor  # noqa: E402

from common import claims  # noqa: E402
from common.clients import CLAIM, make_client  # noqa: E402

QUORUM, TIMEOUT = 3, 8
limit = asyncio.Semaphore(3)                     # at most 3 model calls in flight


@tool
def weather(claim_id: str) -> str:
    """Weather observations and storm warnings for the loss date."""
    if os.environ.get("WEATHER_TIMEOUT", "false").lower() == "true":
        import time
        time.sleep(TIMEOUT + 2)                  # simulate the slow weather API
    return claims.weather(claim_id)


@tool
def fire_brigade(claim_id: str) -> str:
    """The fire brigade incident report."""
    return claims.fire_brigade(claim_id)


@tool
def adjuster(claim_id: str) -> str:
    """The adjuster's site report."""
    return claims.get_adjuster_report(claim_id)


@tool
def sensors(claim_id: str) -> str:
    """Plant sensor readings around the time of loss."""
    return claims.sensors(claim_id)


def build_sources(client):
    make = lambda name, fn: Agent(client=client, name=name, tools=[fn],  # noqa: E731
                                  instructions="Summarise the evidence for the claim in five lines. Facts and times only.")
    return {"weather": make("weather", weather), "fire_brigade": make("fire_brigade", fire_brigade),
            "adjuster": make("adjuster", adjuster), "sensors": make("sensors", sensors)}


async def ask(name, agent, prompt):
    async with limit:
        try:
            result = await asyncio.wait_for(agent.run(prompt), TIMEOUT)
            return name, result.text
        except asyncio.TimeoutError:
            return name, None                    # a timeout is a result, not a crash


async def assess(claim, sources, coordinator, supervisor):
    prompt = f"Evidence for claim {claim}. Facts only, with dates and times."
    answers = await asyncio.gather(*(ask(name, agent, prompt) for name, agent in sources.items()))
    verified = {name: text for name, text in answers if text}
    if len(verified) < QUORUM or "adjuster" not in verified:
        return claim, f"HOLD: quorum not met, verified {sorted(verified)}"
    missing = sorted(set(sources) - set(verified))
    evidence = "\n\n".join(f"## {name}\n{text}" for name, text in verified.items())
    note = f" Note: {missing} unavailable; say so in the assessment." if missing else ""
    draft = await coordinator.run(f"{evidence}\n\nAssess claim {claim}. State the policy section, the deductible and "
                                  f"the business-interruption basis (weeks, waiting period).{note}")   # what the gate checks
    gate = await supervisor.run(draft.text)
    return claim, f"{gate.text}  (sources: {sorted(verified)})"


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        claim, verdict = await assess(CLAIM, build_sources(client), build_coordinator(client), build_supervisor(client))
        print(claim, verdict)


if __name__ == "__main__":
    asyncio.run(main())
