import os
from functools import lru_cache
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def env(name, default=None):
    """Placeholders from .env.example ("<...>") count as unset."""
    value = os.environ.get(name, default)
    return None if value is None or value.startswith("<") else value


MODEL = env("MODEL_DEPLOYMENT_NAME", "gpt-5.4-mini")
EMBEDDING = env("EMBEDDING_DEPLOYMENT_NAME", "text-embedding-3-large")
DIMS = int(env("EMBEDDING_DIMENSIONS", "1024"))
credential = DefaultAzureCredential()


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def index_client():
    return SearchIndexClient(env("SEARCH_ENDPOINT"), credential)


def client(index):
    return SearchClient(env("SEARCH_ENDPOINT"), index, credential)


@lru_cache
def aoai():
    from openai import OpenAI
    token = get_bearer_token_provider(credential, "https://ai.azure.com/.default")
    return OpenAI(base_url=env("AZURE_OPENAI_ENDPOINT").rstrip("/") + "/openai/v1/", api_key=token)  # v1 API, no version


def embed(texts, dims=DIMS):
    """text-embedding-3-large with a dimensions parameter; one string or a list, batched by 16."""
    batch = [texts] if isinstance(texts, str) else list(texts)
    vectors = []
    for i in range(0, len(batch), 16):
        response = aoai().embeddings.create(model=EMBEDDING, input=batch[i:i + 16], dimensions=dims)
        vectors += [d.embedding for d in response.data]
    return vectors[0] if isinstance(texts, str) else vectors


@lru_cache
def project_openai():
    from azure.ai.projects import AIProjectClient
    return AIProjectClient(endpoint=env("FOUNDRY_PROJECT_ENDPOINT"), credential=credential).get_openai_client()


def respond(instructions, user, schema=None):
    """One Responses API call (rewrite, routing); a JSON schema when code reads the answer."""
    kwargs = {}
    if schema:
        kwargs["text"] = {"format": {"type": "json_schema", "name": schema["name"], "schema": schema["schema"], "strict": True}}
    return project_openai().responses.create(model=MODEL, instructions=instructions, input=user, **kwargs).output_text
