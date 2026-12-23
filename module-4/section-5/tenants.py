"""Part 5: isolation by construction. One ClaimStore per tenant; a cross-tenant read returns nothing."""
import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.cosmos.exceptions import CosmosResourceNotFoundError  # noqa: E402

from common.clients import cosmos_db, make_redis  # noqa: E402

claims_db = cosmos_db.get_container_client("claims")
redis = make_redis()


@dataclass(frozen=True)
class Tenant:
    id: str                                   # bound from the broker's token at the edge, never from model text


class ClaimStore:
    """The only way to touch claim data: the tenant is on every call."""

    def __init__(self, tenant: Tenant):
        self.t = tenant.id

    def put(self, claim, doc):
        doc = {**doc, "id": claim, "tenant": self.t}
        claims_db.upsert_item(doc)
        redis.set(f"{self.t}:claim:{claim}", json.dumps(doc), ex=300)

    def get(self, claim):
        hot = redis.get(f"{self.t}:claim:{claim}")
        if hot:
            return json.loads(hot)
        try:
            return claims_db.read_item(claim, partition_key=self.t)
        except CosmosResourceNotFoundError:
            return None                        # absence, not error

    def search(self, text):
        return list(claims_db.query_items("SELECT c.id FROM c WHERE c.tenant = @t AND CONTAINS(c.id, @q)",
                                          parameters=[{"name": "@t", "value": self.t}, {"name": "@q", "value": text}],
                                          partition_key=self.t))


def test_cross_tenant(a: ClaimStore, b: ClaimStore):
    for row in a.search("CLM-"):
        assert b.get(row["id"]) is None, row["id"]
        assert b.search(row["id"]) == [], row["id"]
    print(f"cross-tenant test: {a.t} claims invisible to {b.t}")


if __name__ == "__main__":
    hansa, nordwest = ClaimStore(Tenant("hansa")), ClaimStore(Tenant("nordwest"))
    hansa.put("CLM-77412", {"insured": "Vantor Manufacturing", "repair_weeks": 12})
    nordwest.put("CLM-88031", {"insured": "Kieler Druck AG", "repair_weeks": 2})
    print("hansa reads CLM-77412:", hansa.get("CLM-77412")["insured"])
    print("nordwest reads CLM-77412:", nordwest.get("CLM-77412"))
    test_cross_tenant(hansa, nordwest); test_cross_tenant(nordwest, hansa)
    print("redis keys:", sorted(k for k in redis.scan_iter("*:claim:*")))
