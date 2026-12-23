"""Part 2: the compliance supervisor as a quality gate, in a sequential workflow."""
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from agent_framework import Agent, AgentExecutorResponse, Message, WorkflowContext, executor  # noqa: E402
from agent_framework.orchestrations import SequentialBuilder  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import CLAIM, POLICY, make_client  # noqa: E402
from common.tools import ASSESSOR_TOOLS  # noqa: E402

RULES = ("You are Larkspur's compliance supervisor. RELEASE a reserve only when the draft states: the policy "
         "section that applies, the deductible applied, and the business-interruption basis (weeks and waiting "
         "period). If any one is missing, answer HOLD and name it. Answer in one line starting with RELEASE or HOLD.")


def build_supervisor(client):
    return Agent(client=client, name="compliance", instructions=RULES)


@executor(id="hand_over")
async def hand_over(draft: AgentExecutorResponse, ctx: WorkflowContext[list[Message]]) -> None:
    """The gate reads the assessor's draft as a user message, not as its own earlier turn."""
    await ctx.send_message([Message("user", [f"Draft to check:\n\n{draft.agent_response.text}"])])


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        assessor = Agent(client=client, name="assessor", tools=ASSESSOR_TOOLS,
                         instructions="Assess the claim: coverage position with the policy section, the deductible, "
                                      "damage with quotes, business interruption, and a reserve in EUR.")
        supervisor = build_supervisor(client)
        workflow = SequentialBuilder(participants=[assessor, hand_over, supervisor],
                                     output_from=[assessor, supervisor]).build()
        result = await workflow.run(f"Assess claim {CLAIM} under policy {POLICY}.")
        outputs = result.get_outputs()
        for response in outputs:
            for msg in response.messages:
                if msg.text:                                   # tool-call turns carry no text
                    print(f"\n[{msg.author_name}] {msg.text}")
        verdict = outputs[-1].messages[-1].text
        if not verdict.startswith("RELEASE"):
            raise SystemExit(f"\nheld by compliance: {verdict}")
        print("\nreleased")


if __name__ == "__main__":
    asyncio.run(main())
