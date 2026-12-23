import os
from pathlib import Path

from agent_framework.foundry import FoundryChatClient
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
CLAIM = os.environ.get("CLAIM_ID", "CLM-77412")
TENANT = os.environ.get("TENANT", "hansa")
REGION = os.environ.get("REGION", "germanywestcentral")

credential = DefaultAzureCredential()
cosmos_db = CosmosClient(os.environ["COSMOS_ENDPOINT"], credential).get_database_client(os.environ.get("COSMOS_DATABASE", "larkspur"))


class ClaimsChatClient(FoundryChatClient):
    """gpt-5.4 models can write a "commentary" message (their working notes) next to the "final_answer";
    result.text would join both. Keep the final answer and the tool calls, as final_text() did in module 1."""

    def _parse_response_from_openai(self, response, options):
        output = getattr(response, "output", None) or []
        if any(getattr(i, "phase", None) == "final_answer" or i.type == "function_call" for i in output):
            response = response.model_copy(
                update={"output": [i for i in output if getattr(i, "phase", None) != "commentary"]})
        return super()._parse_response_from_openai(response, options)


def make_client(async_credential):
    return ClaimsChatClient(project_endpoint=ENDPOINT, model=MODEL, credential=async_credential)


def make_redis():
    """Azure Managed Redis with Entra ID (keyless)."""
    from redis import Redis
    from redis_entraid.cred_provider import create_from_default_azure_credential
    provider = create_from_default_azure_credential(("https://redis.azure.com/.default",))
    return Redis(host=os.environ["REDIS_HOST"], port=int(os.environ.get("REDIS_PORT", "10000")), ssl=True,
                 credential_provider=provider, decode_responses=True)
