"""Part 1: the same three questions by keyword, by vector and hybrid.
Run: python section-1/hybrid.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.search import hybrid, keyword, vector  # noqa: E402

ALL = "larkspur-all"
QUESTIONS = ["BI cover after the fire",
             "endorsement BI-2 waiting period",
             "the roof sagged after the fire, what must be replaced?"]

if __name__ == "__main__":
    for question in QUESTIONS:
        print(f"\n{question}")
        for name, search in (("keyword", keyword), ("vector", vector), ("hybrid", hybrid)):
            found = search(ALL, question)
            print(f"  {name:8}", " | ".join(",".join(r["clauses"][:2]) or r["doc"] for r in found))
