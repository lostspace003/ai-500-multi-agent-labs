import os
from pathlib import Path

from agent_framework.foundry import FoundryChatClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
CLAIM = os.environ.get("CLAIM_ID", "CLM-77412")
POLICY = os.environ.get("POLICY_ID", "VM-2291")


class ClaimsChatClient(FoundryChatClient):
    """gpt-5.4 models can write a "commentary" message (their working notes) next to the "final_answer";
    result.text would join both. Keep the final answer and the tool calls, as final_text() did in module 1."""

    def _parse_response_from_openai(self, response, options):
        output = getattr(response, "output", None) or []
        if any(getattr(i, "phase", None) == "final_answer" or i.type == "function_call" for i in output):
            response = response.model_copy(
                update={"output": [i for i in output if getattr(i, "phase", None) != "commentary"]})
        return super()._parse_response_from_openai(response, options)


def make_client(credential):
    """One Foundry chat client for every agent in the module (keyless: AzureCliCredential)."""
    return ClaimsChatClient(project_endpoint=ENDPOINT, model=MODEL, credential=credential)
