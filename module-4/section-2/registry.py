"""Part 2: an authenticated discovery registry in Cosmos DB; register with TTL 300, heartbeat every 60 s, discover by score."""
import asyncio
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.cards import CAPABILITY, CARDS, AgentCard  # noqa: E402
from common.clients import REGION, cosmos_db  # noqa: E402

agents = cosmos_db.get_container_client("agents")        # partition /capability, TTL on


def register(card, capability, region, queue_depth=0, error_rate=0.0, health="ok"):
    agents.upsert_item({"id": f"{card.name}@{region}", "capability": capability, "region": region, "card": card.to_json(),
                        "health": health, "queue_depth": queue_depth, "error_rate_5m": error_rate, "ttl": 300})


async def heartbeat(card, capability, region, every=60):
    while True:
        register(card, capability, region, queue_depth=random.randint(0, 5), error_rate=round(random.random() * 0.05, 3))
        print(f"beat {card.name}@{region}")
        await asyncio.sleep(every)


def score(doc, my_region):
    return (0 if doc["health"] == "ok" else 1, doc["error_rate_5m"], doc["queue_depth"], 0 if doc["region"] == my_region else 1, random.random())


def discover(capability, my_region=REGION):
    docs = list(agents.query_items("SELECT * FROM a WHERE a.capability = @c AND a.health != 'down'",
                                   parameters=[{"name": "@c", "value": capability}], partition_key=capability))
    best = min(docs, key=lambda d: score(d, my_region), default=None)
    return (AgentCard(**best["card"]), best["region"]) if best else (None, None)


async def main():
    for name, card in CARDS.items():
        register(card, CAPABILITY[name], REGION)
    register(CARDS["repair-estimator"], "repair", "swedencentral", queue_depth=9)   # a second region, busier
    print("registered; discovery:")
    for capability in ("assess", "fraud", "repair", "rental"):
        card, region = discover(capability)
        print(f"  {capability:7s} -> {card.name} v{card.version} in {region}")
    print("\nheartbeats every 60 s; Ctrl+C and watch the registrations expire after 300 s")
    await asyncio.gather(*(heartbeat(card, CAPABILITY[name], REGION) for name, card in CARDS.items()))


if __name__ == "__main__":
    asyncio.run(main())
