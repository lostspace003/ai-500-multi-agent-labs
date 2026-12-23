"""Part 2: four cache layers in front of the model: result, semantic (with dependency tags), prompt; exact for comparison.
Run: python section-2/cache.py      (USE_EMBEDDINGS=1 uses your embedding deployment for similarity)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from functools import lru_cache  # noqa: E402

from common.util import jsonl, load  # noqa: E402

CONF = load("cache.yaml")
SYNONYMS = {"excess": "deductible", "garage": "repair", "shop": "repair", "windscreen": "glass", "send": "need",
            "documents": "need", "roof": "roof", "status": "paid", "covered": "cover"}
STOP = {"is", "my", "the", "a", "i", "do", "to", "of", "what", "for", "have", "how", "does", "can", "your", "own", "from", "be", "when", "will", "yet", "has", "high", "use", "choose", "which"}


@lru_cache(maxsize=1)
def client():
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    from openai import OpenAI
    token = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
    return OpenAI(base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/", api_key=token)


@lru_cache(maxsize=None)                               # one sign-in, and one embedding per distinct question
def vector(text):
    if os.environ.get("USE_EMBEDDINGS") == "1":
        return dict(enumerate(client().embeddings.create(model=os.environ["EMBEDDING_DEPLOYMENT"], input=text).data[0].embedding))
    words = [SYNONYMS.get(w, w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]
    return Counter(words)


def cosine(a, b):
    dot = sum(a[k] * b.get(k, 0) for k in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)


def run(questions, layers):
    exact, semantic, served = {}, [], Counter()
    for q in questions:
        if "exact" in layers and q["text"] in exact and q["intent"] not in CONF["semantic_cache"]["never"]:
            served["exact"] += 1
            continue
        if "result" in layers and q["intent"] in CONF["result_cache"]["intents"]:
            served["result"] += 1                    # read from the claim record: no model call
            continue
        if "semantic" in layers and q["intent"] not in CONF["semantic_cache"]["never"]:
            v = vector(q["text"])
            hit = next((s for s in semantic if s["tenant"] == q["tenant"] and cosine(v, s["v"]) >= CONF["semantic_cache"]["threshold"]), None)
            if hit:
                served["semantic"] += 1
                continue
            semantic.append({"v": v, "tenant": q["tenant"], "deps": q["deps"]})
        exact[q["text"]] = True
        served["model"] += 1
    return served


if __name__ == "__main__":
    questions = jsonl("data/cache/questions-2026-11.jsonl")
    price = CONF["eur_per_model_call"]
    for layers in (["exact"], ["result", "semantic"], ["exact", "result", "semantic"]):
        s = run(questions, layers)
        print(f"{' + '.join(layers):26} model calls {s['model']:>3} of {len(questions)}  "
              f"({1 - s['model'] / len(questions):.0%} avoided)  {dict(s)}")
    p = CONF["prompt_cache"]
    print(f"prompt cache: {p['system_prompt_tokens']} system tokens per call billed at {p['discount']:.0%}")
    print("invalidate on a new wording version:", CONF["invalidate_on"])
