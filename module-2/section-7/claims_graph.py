"""Part 7, steps 2 and 3: a small LangGraph StateGraph for Larkspur's inbox.

classify (a small Hugging Face model, local, no token) -> route -> reply_complaint or reply_routine (Foundry model)
"""
import sys
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.graph import END, START, StateGraph  # noqa: E402
from transformers import pipeline  # noqa: E402

from common.langchain_model import make_chat_model  # noqa: E402

# A small public zero-shot model (about 142 MB, MIT license): downloaded once to the Hugging Face cache,
# then run on the CPU. No sign-in, no token. Zero-shot: the labels are ours, not fixed by the model.
classifier = pipeline("zero-shot-classification",
                      model="MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33")
LABELS = ["complaint", "question"]
model = make_chat_model()


class InboxState(TypedDict, total=False):
    message: str      # the policyholder's email
    label: str        # complaint or routine, set by the Hugging Face node
    score: float      # the classifier's confidence
    reply: str        # the draft answer, set by a reply node


def classify(state: InboxState) -> InboxState:
    """The local model as a node: complaint or question; a question is routine."""
    r = classifier(state["message"][:2000], candidate_labels=LABELS,
                   hypothesis_template="This email is a {}.")
    top = r["labels"][0]                                   # labels come back sorted by score
    label = "complaint" if top == "complaint" else "routine"
    return {"label": label, "score": round(r["scores"][0], 3)}


def reply_complaint(state: InboxState) -> InboxState:
    answer = model.invoke([("system", "You are Larkspur Mutual's complaints handler. Apologise once, give a "
                                      "named next step and a date, and offer a call back. Five sentences at most."),
                           ("human", state["message"])])
    return {"reply": answer.content}


def reply_routine(state: InboxState) -> InboxState:
    answer = model.invoke([("system", "You are Larkspur Mutual's claims desk. Answer the question briefly and "
                                      "politely. Three sentences at most."),
                           ("human", state["message"])])
    return {"reply": answer.content}


builder = StateGraph(InboxState)
builder.add_node("classify", classify)
builder.add_node("reply_complaint", reply_complaint)
builder.add_node("reply_routine", reply_routine)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", lambda s: s["label"],          # route on the label
                              {"complaint": "reply_complaint", "routine": "reply_routine"})
builder.add_edge("reply_complaint", END)
builder.add_edge("reply_routine", END)
graph = builder.compile(checkpointer=InMemorySaver())     # every step is saved per thread_id

if __name__ == "__main__":
    for path in sorted((ROOT / "data" / "inbox").glob("*.txt")):
        config = {"configurable": {"thread_id": path.stem}}  # one thread per message
        final = graph.invoke({"message": path.read_text(encoding="utf-8")}, config)
        print(f"=== {path.name}: {final['label']} ({final['score']})\n{final['reply']}\n")
    steps = list(graph.get_state_history({"configurable": {"thread_id": "MSG-2041"}}))
    print(f"checkpoints saved for MSG-2041: {len(steps)}")
