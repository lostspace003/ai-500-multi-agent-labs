"""Part 1: the assessor calls the server. Lists the tools over MCP, then (with a public URL) lets the agent use them."""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import MCP_URL, MODEL, mcp_tool, project_openai  # noqa: E402


async def list_tools():
    async with streamable_http_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(f"{len(tools)} tools at {MCP_URL}")
            for tool in tools:
                print(f"  {tool.name:22} {tool.description}")
            result = await session.call_tool("get_policy_wording", {"policy": "VM-2291", "clause": "4.2"})
            print("\n  tools/call get_policy_wording ->", result.content[0].text[:160], "...")


def ask_the_assessor():
    """The agent side: one Responses API call with the MCP tool; Foundry calls the server for us."""
    openai = project_openai()
    response = openai.responses.create(
        model=MODEL, tools=[mcp_tool()],
        instructions="You are Larkspur's claims assessor. Use the tools; never invent a clause or a quote.",
        input="For claim CLM-77412 under policy VM-2291: quote clause 4.2 and give the latest repair quote in EUR.")
    for item in response.output:
        if item.type == "mcp_call":
            print(f"  tool call  {item.name}({item.arguments})")
    # gpt-5.4 models can return a "commentary" message next to the "final_answer"; output_text joins both
    finals = [i for i in response.output if i.type == "message" and getattr(i, "phase", None) == "final_answer"]
    answer = "".join(p.text for i in finals for p in i.content if p.type == "output_text") or response.output_text
    print("\n" + answer)


if __name__ == "__main__":
    asyncio.run(list_tools())
    if MCP_URL.startswith("https://"):
        ask_the_assessor()
    else:
        print("\nFoundry cannot reach localhost. Run section-1/deploy.sh, set MCP_SERVER_URL, run again.")
