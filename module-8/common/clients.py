import json
import os
from datetime import date
from functools import lru_cache
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
TODAY = date(2026, 9, 22)                      # the day of Jonas's second claim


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


def memories_file(policyholder):
    """Part 1's extraction if it exists, the reference extraction otherwise."""
    own = ROOT / "runs" / f"{policyholder}-memories.json"
    return own if own.exists() else ROOT / "data" / "reference" / f"{policyholder}-memories.json"


def load_memories(policyholder):
    return json.loads(memories_file(policyholder).read_text(encoding="utf-8"))


@lru_cache
def aoai():
    from openai import AzureOpenAI
    token = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
    return AzureOpenAI(azure_endpoint=env("AZURE_OPENAI_ENDPOINT"), azure_ad_token_provider=token, api_version="2024-10-21")


def embed(texts, dims=DIMS):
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


def respond(instructions, user, schema=None, **extra):
    kwargs = dict(extra)
    if schema:
        kwargs["text"] = {"format": {"type": "json_schema", "name": schema["name"], "schema": schema["schema"], "strict": True}}
    return project_openai().responses.create(model=MODEL, instructions=instructions, input=user, **kwargs).output_text


def wrap(tag, text, **attrs):
    attributes = "".join(f' {key}="{value}"' for key, value in attrs.items())
    return f"<{tag}{attributes}>\n{text}\n</{tag}>"
