"""Part 1: the claims tool server. Four tools, one URL. Run: python section-1/server.py (POST /mcp on :8080)."""
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.data import POLICYHOLDERS, VERSION, WORDINGS, book, quotes_latest  # noqa: E402

mcp = FastMCP("larkspur-claims-tools", stateless_http=True, host="0.0.0.0", port=8080)


@mcp.tool()
def get_policy_wording(policy: str, clause: str | None = None) -> dict:
    """Policy wording for a Larkspur policy number, whole or one clause (for example "4.2")."""
    wording = WORDINGS[policy]
    clauses = {clause: wording["clauses"][clause]} if clause else wording["clauses"]
    return {"policy": policy, "effective_from": wording["effective_from"], "clauses": clauses,
            "version": VERSION, "source": "wording-store"}


@mcp.tool()
def get_repair_quote(claim: str) -> dict:
    """Latest quote from the repair network for a claim number (for example CLM-77412)."""
    return {**quotes_latest(claim), "version": VERSION}


@mcp.tool()
def lookup_policyholder(policy: str) -> dict:
    """Policyholder record for a policy number. Part 2 adds the caller's identity and the broker rule."""
    record = {**POLICYHOLDERS[policy], "iban": "[IBAN]"}      # masked until the tool knows who is asking
    return {**record, "policy": policy, "version": VERSION, "source": "policyholder-store"}


@mcp.tool()
def schedule_inspection(claim: str, date: str) -> dict:
    """Book a site inspection for a claim on an ISO date (YYYY-MM-DD); returns the booking reference."""
    return {**book(claim, date), "version": VERSION}


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "server": "larkspur-claims-tools", "version": VERSION})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
