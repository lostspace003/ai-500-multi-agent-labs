"""Part 3: Cosmos DB durable, Managed Redis hot, pub/sub invalidation. Write-through, Cosmos DB first."""
import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import claims  # noqa: E402
from common.clients import CLAIM, TENANT, cosmos_db, make_redis  # noqa: E402

claims_db = cosmos_db.get_container_client("claims")      # partition /tenant
redis = make_redis()
KEY = lambda tenant, claim: f"{tenant}:claim:{claim}"      # noqa: E731


def seed():
    claims_db.upsert_item({"id": CLAIM, "tenant": TENANT, "version": 1, "repair_weeks": 6, "fnol": claims.get_fnol(CLAIM)[:400]})
    redis.delete(KEY(TENANT, CLAIM))


def read(tenant, claim):
    started = time.perf_counter()
    hot = redis.get(KEY(tenant, claim))
    if hot:
        return json.loads(hot), f"redis {1000 * (time.perf_counter() - started):.1f} ms"
    doc = claims_db.read_item(claim, partition_key=tenant)
    redis.set(KEY(tenant, claim), json.dumps(doc), ex=300)
    return doc, f"cosmos {1000 * (time.perf_counter() - started):.1f} ms"


def write(tenant, claim, changes):
    doc = claims_db.read_item(claim, partition_key=tenant)
    doc.update(changes); doc["version"] = doc.get("version", 0) + 1
    claims_db.upsert_item(doc)                                           # 1 durable
    redis.set(KEY(tenant, claim), json.dumps(doc), ex=300)               # 2 hot
    redis.publish(f"{tenant}:claim:{claim}", f"changed v{doc['version']}")  # 3 tell the readers
    return doc


def subscribe(tenant, claim):
    sub = redis.pubsub(); sub.subscribe(f"{tenant}:claim:{claim}")
    print(f"subscribed to {tenant}:claim:{claim}; waiting...")
    for msg in sub.listen():
        if msg["type"] == "message":
            print("invalidated:", msg["data"])


if __name__ == "__main__":
    if "--subscribe" in sys.argv:
        subscribe(TENANT, CLAIM)
    else:
        seed()
        print(read(TENANT, CLAIM)[1])            # miss -> cosmos, fills redis
        print(read(TENANT, CLAIM)[1])            # hit -> redis
        doc = write(TENANT, CLAIM, {"repair_weeks": 12})
        print(f"wrote v{doc['version']} repair_weeks=12; readers notified")
        print(read(TENANT, CLAIM)[0]["repair_weeks"], read(TENANT, CLAIM)[1])
