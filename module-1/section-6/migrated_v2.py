"""Part 6: the same intake agent on Agents v2: a named version, a conversation, responses and items."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.ai.projects.models import PromptAgentDefinition  # noqa: E402

from common.claims import record_fnol_tool, run_tool  # noqa: E402
from common.clients import MODEL, openai, project  # noqa: E402
from common.loop import final_text  # noqa: E402

INTAKE = ("You are Larkspur Mutual's claims-intake assistant. Collect the policy number (format VM-####), what happened, "
          "where and when. When you have all four, call record_fnol once and give the policyholder the claim number.")

# before (v1): create_agent + threads + runs + requires_action polling (see legacy_v1.py)
agent = project.agents.create_version(
    agent_name="larkspur-claims-intake",
    definition=PromptAgentDefinition(model=MODEL, instructions=INTAKE, tools=[record_fnol_tool]))
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()                 # was: threads.create()
print(f"agent {agent.name} v{agent.version}, conversation {conversation.id}")


def turn(text):
    response = openai.responses.create(conversation=conversation.id, input=text, extra_body=AGENT)
    while True:
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:                                        # was: run.status checks
            return final_text(response)
        outputs = [{"type": "function_call_output", "call_id": c.call_id, "output": run_tool(c)} for c in calls]
        response = openai.responses.create(conversation=conversation.id, input=outputs, extra_body=AGENT)


if __name__ == "__main__":
    print("Try: A tree fell on my van at 07:10 this morning on Hansastrasse in Bremen. My policy is VM-1180.  Type quit to exit.")
    while True:
        text = input("\nYou: ").strip()
        if text.lower() in ("quit", "exit"):
            break
        print("\nAgent:", turn(text))
