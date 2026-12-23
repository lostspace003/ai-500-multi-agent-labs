"""Part 4: optimistic concurrency with ETags. Two writers, one document, no lost update."""
import sys
import threading
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.core import MatchConditions  # noqa: E402
from azure.cosmos.exceptions import CosmosAccessConditionFailedError, CosmosResourceNotFoundError  # noqa: E402

from common.clients import CLAIM, TENANT, cosmos_db  # noqa: E402

claims_db = cosmos_db.get_container_client("claims")
USE_ETAG = "--no-etag" not in sys.argv


def read(tenant, claim):
    doc = claims_db.read_item(claim, partition_key=tenant)
    return doc, doc["_etag"]


def apply(doc, changes):
    doc.update(changes); doc["version"] = doc.get("version", 0) + 1
    return doc


def update(name, tenant, claim, changes, barrier, attempts=3):
    doc, etag = read(tenant, claim)
    barrier.wait()                                           # both have read the same version
    for n in range(attempts):
        try:
            if USE_ETAG:
                claims_db.replace_item(doc["id"], apply(doc, changes), etag=etag, match_condition=MatchConditions.IfNotModified)
            else:
                claims_db.replace_item(doc["id"], apply(doc, changes))
            print(f"{name}: wrote v{doc['version']}")
            return
        except CosmosAccessConditionFailedError:
            print(f"{name}: 412 on etag {etag}; re-read and retry {n + 1}")
            doc, etag = read(tenant, claim)
    raise SystemExit(f"{name}: three conflicts, hold for the desk")


def reset(tenant, claim):
    """Every run starts from the same claim: repair_weeks 6, no fraud flags (so a lost update shows)."""
    try:
        doc, _ = read(tenant, claim)
    except CosmosResourceNotFoundError:
        doc = {"id": claim, "tenant": tenant, "version": 0}
    doc.pop("fraud_flags", None); doc["repair_weeks"] = 6
    claims_db.upsert_item({k: v for k, v in doc.items() if not k.startswith("_")})
    return read(tenant, claim)[0]


if __name__ == "__main__":
    base = reset(TENANT, CLAIM)
    print(f"start v{base.get('version')} repair_weeks={base.get('repair_weeks')} flags={base.get('fraud_flags')}")
    barrier = threading.Barrier(2)
    writers = [threading.Thread(target=update, args=("damage", TENANT, CLAIM, {"repair_weeks": 12}, barrier)),
               threading.Thread(target=update, args=("fraud", TENANT, CLAIM, {"fraud_flags": ["F1", "F2"]}, barrier))]
    for w in writers: w.start()
    for w in writers: w.join()
    final, _ = read(TENANT, CLAIM)
    print(f"final v{final['version']} repair_weeks={final.get('repair_weeks')} flags={final.get('fraud_flags')}"
          + ("" if USE_ETAG else "   <- one update is lost without ETags"))
