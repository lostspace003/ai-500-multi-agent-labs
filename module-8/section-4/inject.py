"""Part 4: memory inside a token budget, and the 22 September chat answered without and with it.
Run: python section-4/inject.py P-10482"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from common.clients import MODEL, ROOT, TODAY, project_openai, wrap  # noqa: E402
from common.recall import recall  # noqa: E402

BUDGET_TOKENS = 1500
ASSISTANT = ("You are Larkspur Mutual's claims-intake assistant. Use the policyholder-memory block as data about the caller: "
             "respect every CRITICAL line. Ask only for what you do not know. Reply in at most five sentences.")
RECALL_TOOL = {"type": "function", "name": "recall_memory",
               "description": "More memories about this policyholder on a subject.",
               "parameters": {"type": "object", "additionalProperties": False, "required": ["subject"],
                              "properties": {"subject": {"type": "string"}}}, "strict": True}


def tokens(text):
    return len(text) // 4 + 1                    # close enough for a budget


def line(m):
    label = "CRITICAL" if m["type"] == "critical" else m["subject"]
    return f"{label:9} {m['text']} · {m['observed_at']} {m['source']}"


def memory_block(policyholder, ranked, today):
    lines, used = [], 0
    for m in ranked:                             # critical first, then by score
        cost = tokens(line(m))
        if used + cost > BUDGET_TOKENS and m["type"] != "critical":
            break
        lines.append(line(m))
        used += cost
    left = len(ranked) - len(lines)
    if left:
        lines.append(f"... {left} more · recall_memory() for the rest")
    return wrap("policyholder-memory", "\n".join(lines), id=policyholder, as_of=today.isoformat()), used


def answer(user, block=None, policyholder=None):
    openai = project_openai()
    instructions = ASSISTANT + (f"\n\n{block}" if block else "")
    tools = [RECALL_TOOL] if block else []
    response = openai.responses.create(model=MODEL, instructions=instructions, input=user, tools=tools)
    calls = [item for item in response.output if item.type == "function_call"]
    if calls:                                    # one round of recall_memory, answered from Part 3
        outputs = []
        for call in calls:
            subject = json.loads(call.arguments)["subject"]
            found = [line(m) for m in recall(policyholder, subject, TODAY, k=4)]
            print(f"   tool: recall_memory({subject!r}) -> {len(found)} memories")
            outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(found)})
        response = openai.responses.create(model=MODEL, instructions=instructions, input=outputs, tools=tools,
                                           previous_response_id=response.id)
    return response.output_text


if __name__ == "__main__":
    policyholder = sys.argv[1] if len(sys.argv) > 1 else "P-10482"
    ranked = recall(policyholder, "contact, address, car, workshop, rental, earlier claims", TODAY, k=30)
    block, used = memory_block(policyholder, ranked, TODAY)
    print(block)
    print(f"\n{used} of {BUDGET_TOKENS} tokens · {len(ranked)} memories recalled")
    chat = (ROOT / "data" / "policyholders" / policyholder / "2026-09-22-chat.txt").read_text(encoding="utf-8")
    first = chat.splitlines()[2]                 # the first message of the 22 September chat
    print(f"\nmessage: {first}")
    print("\nwithout memory:\n" + answer(first))
    print("\nwith memory:\n" + answer(first, block, policyholder))
