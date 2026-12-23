import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def env(name, default=None):
    """Placeholders from .env.example ("<...>") count as unset."""
    value = os.environ.get(name, default)
    return None if value is None or value.startswith("<") else value


MODEL = env("MODEL_DEPLOYMENT_NAME", "gpt-5.4-mini")
MCP_URL = env("MCP_SERVER_URL", "http://localhost:8080/mcp")
credential = DefaultAzureCredential()


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def project_openai():
    """Runtime client for the Responses API; lazy, so the tool server itself needs no Foundry endpoint."""
    project = AIProjectClient(endpoint=env("FOUNDRY_PROJECT_ENDPOINT"), credential=credential)
    return project.get_openai_client()


READ_TOOLS = {"never": {"tool_names": ["get_policy_wording", "get_repair_quote", "lookup_policyholder"]}}


def mcp_tool(label="larkspur-claims-tools", url=MCP_URL, token=None, approval=READ_TOOLS):
    """The MCP tool entry for a Responses API call: the agent names the server, Foundry calls it.
    Read tools never need approval; schedule_inspection keeps the default, always."""
    tool = {"type": "mcp", "server_label": label, "server_url": url, "require_approval": approval}
    if token:
        tool["headers"] = {"Authorization": f"Bearer {token}"}
    return tool
