"""The memory store: Cosmos DB for NoSQL with vector search, or a local JSON store when COSMOS_ENDPOINT is unset.
Both are partitioned by policyholder_id; every read and write names the partition."""
import json
import math

from .clients import DIMS, ROOT, credential, embed, env

DATABASE = env("COSMOS_DATABASE", "larkspur")
VECTOR_POLICY = {"vectorEmbeddings": [{"path": "/embedding", "dataType": "float32",
                                       "distanceFunction": "cosine", "dimensions": DIMS}]}
INDEX_POLICY = {"indexingMode": "consistent", "includedPaths": [{"path": "/*"}],
                "excludedPaths": [{"path": "/embedding/*"}],
                "vectorIndexes": [{"path": "/embedding", "type": "quantizedFlat"}]}
SEARCH = """SELECT TOP @k c.id, c.type, c.subject, c.text, c.importance,
       c.observed_at, c.source, c.status, c.superseded_by,
       VectorDistance(c.embedding, @v) AS similarity
FROM c WHERE c.status = 'active'
ORDER BY VectorDistance(c.embedding, @v)"""


class LocalContainer:
    """Same calls as a Cosmos container client, stored in runs/local-<name>.json."""

    def __init__(self, name):
        self.path = ROOT / "runs" / f"local-{name}.json"
        self.items = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def _save(self):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(self.items), encoding="utf-8")

    def upsert_item(self, item):
        self.items = [i for i in self.items if i["id"] != item["id"]] + [item]
        self._save()

    create_item = upsert_item

    def delete_item(self, item, partition_key):
        self.items = [i for i in self.items if not (i["id"] == item and i["policyholder_id"] == partition_key)]
        self._save()

    def partition(self, policyholder):
        return [i for i in self.items if i["policyholder_id"] == policyholder]


def container(name="memories"):
    if not env("COSMOS_ENDPOINT"):
        return LocalContainer(name)
    from azure.cosmos import CosmosClient
    client = CosmosClient(env("COSMOS_ENDPOINT"), credential)
    return client.get_database_client(DATABASE).get_container_client(name)


def items(policyholder, name="memories"):
    c = container(name)
    if isinstance(c, LocalContainer):
        return c.partition(policyholder)
    return list(c.query_items("SELECT * FROM c", partition_key=policyholder))


def remember(memory, vector=None):
    vector = vector or embed(f"{memory['subject']}: {memory['text']}")
    container().upsert_item({**memory, "embedding": vector})


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def search(policyholder, question, k=10):
    vector = embed(question)
    c = container()
    if isinstance(c, LocalContainer):
        found = [{**{key: v for key, v in m.items() if key != "embedding"}, "similarity": cosine(m["embedding"], vector)}
                 for m in c.partition(policyholder) if m["status"] == "active"]
        return sorted(found, key=lambda m: m["similarity"], reverse=True)[:k]
    return list(c.query_items(SEARCH, parameters=[{"name": "@k", "value": k}, {"name": "@v", "value": vector}],
                              partition_key=policyholder))      # never cross-partition
