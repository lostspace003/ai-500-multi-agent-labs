import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
CLAIM = os.environ.get("CLAIM_ID", "CLM-77412")
POLICY = "VM-2291"
# Prompt Shields lives on the Foundry resource (AI Services); no new resource, no keys
SAFETY_ENDPOINT = os.environ["CONTENT_SAFETY_ENDPOINT"].rstrip("/")

credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=credential)
openai = project.get_openai_client()          # runtime client: responses


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def prompt(version):
    """System prompts are versioned files, never string literals in code."""
    return read(f"prompts/claims-assessor/{version}.txt")


def assess(instructions, user, schema=None, previous=None):
    """One Responses API call. A JSON schema makes the output something code can verify."""
    kwargs = {}
    if schema:
        kwargs["text"] = {"format": {"type": "json_schema", "name": schema["name"],
                                     "schema": schema["schema"], "strict": True}}
    if previous:
        kwargs["previous_response_id"] = previous
    return openai.responses.create(model=MODEL, instructions=instructions, input=user, **kwargs)
