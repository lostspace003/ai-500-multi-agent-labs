"""Part 3: precision at five and MRR per source on a labelled set; one JSON file per run; a gate against a baseline.
Run: python section-3/evaluate.py <label> [--semantic] [--routed] [--baseline baseline]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import argparse  # noqa: E402
import csv  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from collections import defaultdict  # noqa: E402
from statistics import mean  # noqa: E402

from common.clients import ROOT, read, write  # noqa: E402
from common.search import hybrid, reranked  # noqa: E402

ALL = "larkspur-all"
QUERIES = list(csv.DictReader(read("data/eval/queries.csv").splitlines()))


def score(retrieved, relevant, k=5):
    hits = [bool(set(c) & relevant) for c in retrieved[:k]]
    p_at_k = sum(hits) / min(k, len(relevant))
    first = next((i for i, h in enumerate(hits, 1) if h), None)
    return min(p_at_k, 1.0), (1 / first if first else 0.0)


def run(label, search):
    by_source = defaultdict(list)
    for q in QUERIES:
        retrieved = [r["clauses"] for r in search(q["query"])]
        p, rr = score(retrieved, set(q["relevant"].split("|")))
        for source in q["sources"].split("|"):
            by_source[source].append((p, rr))
    result = {s: {"p@5": round(mean(p for p, _ in v), 3), "mrr": round(mean(r for _, r in v), 3), "n": len(v)}
              for s, v in sorted(by_source.items())}
    write(f"runs/{label}.json", json.dumps(result, indent=1))
    return result


def gate(base, new, tolerance=0.03):
    return [f"{s} {m} {base[s][m]:.2f} -> {new[s][m]:.2f}"
            for s in base if s in new for m in ("p@5", "mrr")
            if new[s][m] < base[s][m] - tolerance]


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--semantic", action="store_true")
    parser.add_argument("--routed", action="store_true")
    parser.add_argument("--baseline", default="baseline")
    args = parser.parse_args()
    if args.routed:
        routing = load("section-4/routing.py", "routing")
        search = lambda q: routing.routed_search(q)[0]      # noqa: E731
    elif args.semantic:
        search = lambda q: reranked(ALL, q)[1]              # noqa: E731
    else:
        search = lambda q: hybrid(ALL, q)                   # noqa: E731
    result = run(args.label, search)
    base_file = ROOT / "runs" / f"{args.baseline}.json"
    base = json.loads(base_file.read_text()) if args.label != args.baseline and base_file.exists() else None
    print(f"\n{args.label}" + (f" against {args.baseline}" if base else ""))
    for source, m in result.items():
        line = f"  {source:13} n={m['n']:2}  p@5 {m['p@5']:.2f}  mrr {m['mrr']:.2f}"
        if base and source in base:
            line += f"   ({base[source]['p@5']:.2f} / {base[source]['mrr']:.2f})"
        print(line)
    if base:
        failed = gate(base, result)
        if failed:
            print("\nGATE FAILED: " + "; ".join(failed))
            sys.exit(1)
        print("\nGATE PASSED")
