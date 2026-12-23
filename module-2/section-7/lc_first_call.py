"""Part 7, step 1: LangChain on Larkspur's Foundry deployment. One call, keyless."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.langchain_model import make_chat_model  # noqa: E402

model = make_chat_model()
reply = model.invoke([
    ("system", "You answer for Larkspur Mutual's claims desk in two sentences."),
    ("human", "A broker asks: what does Larkspur need in a first notice of loss for a storm-damaged roof?"),
])
print(reply.content)
print("\nmodel:", reply.response_metadata.get("model_name"), "| tokens:", reply.usage_metadata)
