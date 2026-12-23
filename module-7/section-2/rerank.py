"""Part 2: hybrid against hybrid + semantic ranker; a rewrite only for vague follow-ups.
Run: python section-2/rerank.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.search import hybrid, needs_rewrite, reranked  # noqa: E402

ALL = "larkspur-all"
QUESTIONS = ["When must a deformed purlin be replaced?", "Can Vantor replace the oven instead of repairing it?",
             "endorsement BI-2 waiting period"]
CONTEXT = "Claim CLM-77412, fire in hall B of Vantor Manufacturing, policy VM-2291; the oven and conveyor were discussed."


def show(label, found):
    print(f"  {label}")
    for r in found:
        score = f"{r['reranker']:.2f}" if r["reranker"] is not None else f"{r['score']:.4f}"
        print(f"    {score:>7}  {','.join(r['clauses'][:2]) or r['doc']:28} {r['caption'][:70]}")


if __name__ == "__main__":
    for question in QUESTIONS:
        print(f"\n{question}")
        show("hybrid", hybrid(ALL, question))
        show("hybrid + semantic ranker", reranked(ALL, question)[1])
    for follow_up in ("and the roof?", "BI-2 waiting period"):
        print(f"\nfollow-up: {follow_up!r}  rewrite? {needs_rewrite(follow_up)}")
        used, found = reranked(ALL, follow_up, context=CONTEXT)
        print(f"  query used: {used}")
        show("reranked", found)
