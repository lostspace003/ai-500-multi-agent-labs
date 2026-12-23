"""Part 0: check Azure AI Search access and one embedding call before Section 1."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def filled(name):
    v = os.environ.get(name, "")
    return v if v and "<" not in v else ""


load_env()
missing = [k for k in ("SEARCH_ENDPOINT", "AZURE_OPENAI_ENDPOINT", "EMBEDDING_DEPLOYMENT_NAME") if not filled(k)]
if missing:
    sys.exit("Fill in .env first: " + ", ".join(missing))

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from azure.search.documents.indexes import SearchIndexClient
from openai import OpenAI

cred = DefaultAzureCredential()
indexes = SearchIndexClient(os.environ["SEARCH_ENDPOINT"], cred)
names = list(indexes.list_index_names())
print("Search service  ", os.environ["SEARCH_ENDPOINT"])
print("Indexes         ", len(names), names[:5])
stats = indexes.get_service_statistics()
print("Storage used    ", stats.counters.storage_size_counter.usage, "bytes")

aoai = OpenAI(base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
              api_key=get_bearer_token_provider(cred, "https://ai.azure.com/.default"))
dims = int(os.environ.get("EMBEDDING_DIMENSIONS", "1024"))
vec = aoai.embeddings.create(model=os.environ["EMBEDDING_DEPLOYMENT_NAME"], input="burst pipe under the kitchen floor",
                             dimensions=dims).data[0].embedding
print("Embedding       ", len(vec), "dimensions")
print("Ready for Part 1. Confirm the semantic ranker is on: portal > Search service > Settings > Premium features.")
