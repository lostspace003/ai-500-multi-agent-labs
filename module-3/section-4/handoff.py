"""Part 4: the first handoff is rejected (no repair_weeks, no currency); the second is accepted."""
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402
from common.handoff import Handoff, hand_over  # noqa: E402
from common.specialists import build  # noqa: E402


async def main():
    async with AzureCliCredential() as credential:
        s = build(make_client(credential))
        first = Handoff(task="Compute business interruption for the repair scenario.", context={"claim": CLAIM, "policy": POLICY},
                        evidence=["A-77412", "Q-77412"], constraints={"budget_tokens": 1200, "format": "json"})
        result = await hand_over(s["damage_assessor"], s["bi_analyst"], first)
        print("\n[bi_analyst] repair scenario:", result.text[:600])
        second = Handoff(task="Compute business interruption for the replace scenario.",
                         context={"claim": CLAIM, "policy": POLICY, "currency": "EUR", "repair_weeks": 9, "indemnity_months": 12},
                         evidence=["A-77412", "Q-77412"], constraints={"budget_tokens": 1200, "format": "json"})
        result = await hand_over(s["damage_assessor"], s["bi_analyst"], second)
        print("\n[bi_analyst] replace scenario:", result.text[:600])


if __name__ == "__main__":
    asyncio.run(main())
