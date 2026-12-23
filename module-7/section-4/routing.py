"""Part 4: one index per source, a router (rules, then a classifier), parallel queries merged on the reranker score.
Run: python section-4/routing.py --build [--chunker fixed|structure]   then   python section-4/routing.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

from common.clients import respond  # noqa: E402
from common.documents import SOURCES, chunks  # noqa: E402
from common.search import build, reranked  # noqa: E402

INDEX = {s: f"larkspur-{s}" for s in SOURCES}
WEIGHT = {"wordings": 1.0, "endorsements": 0.5, "guides": 1.5, "notes": 1.0}
RULES = [(r"\b[A-Z]{2}-\d\b", "endorsements"),
         (r"\b\d+\.\d+\b|VM-\d+|NW-\d+", "wordings"),
         (r"purlin|burner|conveyor|windscreen|recalibrat", "guides"),
         (r"\bnotes?\b|\bCLM-\d+", "notes")]
CLASSIFY = ("Pick the Larkspur sources that can answer an adjuster's question. "
            "wordings: what a policy covers or excludes, settlement basis, conditions, deductibles. "
            "endorsements: add-ons such as business interruption, flood or cyber extensions. "
            "guides: repair methods, labour and lead times. "
            "notes: what happened on a specific claim, calls, history. "
            "Return one or two sources and your confidence from 0 to 1.")
ROUTE = {"name": "route", "schema": {"type": "object", "additionalProperties": False, "required": ["sources", "confidence"],
         "properties": {"sources": {"type": "array", "items": {"type": "string", "enum": list(SOURCES)}},
                        "confidence": {"type": "number"}}}}


def route(query):
    hits = {source for pattern, source in RULES if re.search(pattern, query, re.I)}
    if hits:
        return sorted(hits), "rule"
    choice = json.loads(respond(CLASSIFY, query, schema=ROUTE))
    if choice["confidence"] < 0.6 or not choice["sources"]:
        return list(SOURCES), "all"
    return choice["sources"], "classifier"


def normalized(rows):
    """For a source without the ranker: min-max on the hybrid score, onto the reranker's 0-4 scale."""
    scores = [r["score"] for r in rows]
    low, high = min(scores, default=0), max(scores, default=0)
    for r in rows:
        if r["reranker"] is None:
            r["reranker"] = 4 * (r["score"] - low) / (high - low) if high > low else 2.0
    return rows


def routed_search(query, top=5):
    sources, how = route(query)
    with ThreadPoolExecutor(len(sources)) as pool:
        lists = list(pool.map(lambda s: normalized(reranked(INDEX[s], query, weight=WEIGHT[s], top=top)[1]), sources))
    merged = sorted((r for rs in lists for r in rs), key=lambda r: r["reranker"], reverse=True)
    return merged[:top], sources, how


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--chunker", default="fixed", choices=["fixed", "structure"])
    args = parser.parse_args()
    if args.build:
        for source in SOURCES:
            build(INDEX[source], chunks(source, args.chunker))
        sys.exit(0)
    for question in ["endorsement BI-2 waiting period", "When must a deformed purlin be replaced?",
                     "Is the oven repair covered and how long will it take?", "Has the roof leaked before at the Hamburg plant?",
                     "What happens if the plant was underinsured?", "Is restoring the production database covered after the fire?"]:
        found, sources, how = routed_search(question)
        print(f"\n{question}\n  route: {', '.join(sources)} ({how})")
        for r in found:
            print(f"    {r['reranker']:.2f}  {r['source']:13} {','.join(r['clauses'][:2]) or r['doc']}")
