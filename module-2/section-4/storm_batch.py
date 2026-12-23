"""Part 4: the storm batch. Twelve claims; verdicts land as they complete."""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
for part in ("section-2", "section-3", "section-4"):
    sys.path.append(str(ROOT / part))
from azure.identity.aio import AzureCliCredential  # noqa: E402
from hub import build_coordinator  # noqa: E402
from parallel import assess, build_sources  # noqa: E402
from supervisor import build_supervisor  # noqa: E402

from common import claims  # noqa: E402
from common.clients import make_client  # noqa: E402


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        sources, coordinator, supervisor = build_sources(client), build_coordinator(client), build_supervisor(client)
        tasks = [assess(row["claim_id"], sources, coordinator, supervisor) for row in claims.storm_batch()]
        for done in asyncio.as_completed(tasks):          # out of order, as they land
            claim, verdict = await done
            print(f"{claim}  {verdict[:140]}")


if __name__ == "__main__":
    asyncio.run(main())
