"""Part 2: the Agents v2 assessor with function tools, and the four-step loop."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.ai.projects.models import PromptAgentDefinition  # noqa: E402

from common import claims  # noqa: E402
from common.clients import CLAIM, MODEL, POLICY, openai, project, runs  # noqa: E402
from common.loop import final_text, wait  # noqa: E402

MAX_ITERATIONS = 12
RULES = ("You are Larkspur Mutual's claims assessor for commercial property. "
         "Always read the policy first, then the adjuster report, the quotes and the business-interruption figures. "
         "State the coverage position with the policy section, apply the deductibles, and recommend a reserve in EUR "
         "for property damage plus business interruption. Be explicit about what is uncertain.")

# 1. Admin client: a named, versioned agent. Runtime client: a conversation
agent = project.agents.create_version(
    agent_name="larkspur-claims-assessor",
    definition=PromptAgentDefinition(model=MODEL, instructions=RULES, tools=claims.ASSESSOR_TOOLS))
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()
print(f"agent {agent.name} v{agent.version}, conversation {conversation.id}")


def step(user_input):
    """One response on the conversation, run in the background and polled to the end (part 1)."""
    return wait(openai.responses.create(conversation=conversation.id, input=user_input,
                                        background=True, extra_body=AGENT))


# 2. The four-step loop: request -> function_call items -> function_call_output items -> message
response = step(f"Assess claim {CLAIM} under policy {POLICY}.")
for iteration in range(MAX_ITERATIONS):
    calls = [item for item in response.output if item.type == "function_call"]
    if not calls:
        break                                   # a message item: the turn is done
    outputs = []
    for call in calls:
        result = claims.run_tool(call)
        print(f"  [{iteration + 1}] ran {call.name}({call.arguments}) -> {len(result)} chars")
        outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
    response = step(outputs)
else:
    raise RuntimeError("max iterations reached: a signal, not a success")

print("\n" + final_text(response))
runs.upsert_item({"id": f"{CLAIM}-session", "sessionId": CLAIM, "type": "session",
                  "conversationId": conversation.id, "agent": agent.name, "version": agent.version,
                  "lastResponseId": response.id})
print("\nconversation:", conversation.id)
