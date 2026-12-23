"""Part 6: embedding dimensions against storage and P@5; a reranker threshold per source, swept on the labelled set.
Run: python section-6/thresholds.py dims   |   python section-6/thresholds.py sweep"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import importlib.util  # noqa: E402

import numpy as np  # noqa: E402

from common.clients import ROOT, embed  # noqa: E402
from common.documents import chunks  # noqa: E402


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evaluate = load("section-3/evaluate.py", "evaluate")


def shorten(matrix, dims):
    """What the dimensions parameter does: keep the first dims values, then re-normalise."""
    cut = matrix[:, :dims]
    return cut / np.linalg.norm(cut, axis=1, keepdims=True)


def dims():
    corpus = chunks("wordings", "structure") + chunks("endorsements", "structure")
    queries = [q for q in evaluate.QUERIES if set(q["sources"].split("|")) & {"wordings", "endorsements"}]
    full_docs = np.array(embed([f"{c['title']}\n{c['content']}" for c in corpus], dims=3072))
    full_queries = np.array(embed([q["query"] for q in queries], dims=3072))
    print(f"{len(corpus)} chunks, {len(queries)} questions")
    for d in (3072, 1024, 256):
        docs, qs = shorten(full_docs, d), shorten(full_queries, d)
        scores = []
        for q, vector in zip(queries, qs):
            top = np.argsort(-(docs @ vector))[:5]
            scores.append(evaluate.score([corpus[i]["clauses"] for i in top], set(q["relevant"].split("|")))[0])
        print(f"  {d:5} dims  {d * 4 / 1024:5.1f} KB per chunk  P@5 {np.mean(scores):.2f}")


def frange(start, stop, step):
    return [round(start + i * step, 2) for i in range(int((stop - start) / step) + 1)]


def sweep(results, steps=frange(1.0, 3.0, 0.2), min_recall=0.85):
    best = {}
    for source in sorted({r["source"] for r in results}):
        rows = [r for r in results if r["source"] == source]
        relevant = [r for r in rows if r["relevant"]]
        options = []
        for cut in steps:
            kept = [r for r in rows if r["reranker"] >= cut]
            hits = [r for r in kept if r["relevant"]]
            precision = len(hits) / len(kept) if kept else 0.0
            recall = len(hits) / len(relevant) if relevant else 1.0
            options.append((cut, precision, recall))
            print(f"  {source:13} >= {cut:.1f}  kept {len(kept):3}  p {precision:.2f}  r {recall:.2f}")
        ok = [o for o in options if o[2] >= min_recall]
        best[source] = max(ok, key=lambda o: o[1])[0] if ok else steps[0]
    return best


if __name__ == "__main__":
    if sys.argv[1:] == ["dims"]:
        dims()
    else:
        routing = load("section-4/routing.py", "routing")
        results = []
        for q in evaluate.QUERIES:
            relevant = set(q["relevant"].split("|"))
            for r in routing.routed_search(q["query"], top=10)[0]:
                results.append({**r, "relevant": bool(set(r["clauses"]) & relevant), "query": q["id"]})
        best = sweep(results)
        print("\nthreshold per source:", best)
        roof = [r for r in results if r["query"] == "q29" and r["relevant"]]
        if roof:
            print(f"q29 roof-leak note: reranker {roof[0]['reranker']:.2f}; kept at the notes threshold {best.get('notes')}")
