"""Part 3: similarity alone against the blended score; contradictions linked; a small recall set measured.
Run: python section-3/recall.py P-10482   (after section-2/store.py load)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
from collections import defaultdict  # noqa: E402

from common.clients import TODAY, read  # noqa: E402
from common.memory import items, search  # noqa: E402
from common.recall import NeedsReview, conflicts, recall, score, supersede  # noqa: E402

QUESTIONS = ["How do we contact him, and where is the car?", "Which workshop should do the repair?"]


def link_contradictions(policyholder):
    by_subject = defaultdict(list)
    for m in items(policyholder):
        if m["status"] == "active" and m["type"] != "history" and m["subject"] != "smalltalk":
            by_subject[m["subject"]].append(m)
    for subject, group in by_subject.items():
        group.sort(key=lambda m: m["observed_at"])
        for old, new in zip(group, group[1:]):
            verdict = conflicts(old, new)
            if not verdict["conflict"]:
                continue
            try:
                supersede(old, new)
                print(f"  superseded  {old['id']} → {new['id']}  ({subject}: {verdict['reason'][:60]})")
            except NeedsReview as review:
                print(f"  REVIEW      {review}")


def show(policyholder, question):
    print(f"\n{question}")
    plain = search(policyholder, question, k=5)
    print("  similarity alone:", " | ".join(f"{m['id'][-4:]} {m['subject']}" for m in plain))
    ranked = recall(policyholder, question, TODAY, k=5)
    print("  ranked:          ", " | ".join(f"{m['id'][-4:]} {m['subject']}{' (critical)' if m['type'] == 'critical' else ''}"
                                         for m in ranked))


def hit(memory, expected):
    for option in expected.split("|"):
        kind, _, subject = option.rpartition(":")
        if memory["subject"] == subject and (not kind or memory["type"] == kind):
            return True
    return False


def measure():
    rows = list(csv.DictReader(read("data/eval/recall.csv").splitlines()))
    hits = sum(any(hit(m, r["expected"]) for m in recall(r["policyholder_id"], r["question"], TODAY, k=3)) for r in rows)
    print(f"\nrecall set: {hits} of {len(rows)} questions answered in the top 3")


if __name__ == "__main__":
    policyholder = sys.argv[1] if len(sys.argv) > 1 else "P-10482"
    print(f"before linking ({policyholder}, as of {TODAY})")
    for question in QUESTIONS:
        show(policyholder, question)
    print("\nlinking contradictions")
    link_contradictions(policyholder)
    print("\nafter linking")
    for question in QUESTIONS:
        show(policyholder, question)
    measure()
