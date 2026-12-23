"""Part 4: a rolling window plus important older turns, inside each agent's token budget; documents retrieved, not replayed.
Run: python section-4/budget.py claims-assessor"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.util import jsonl, load, tokens  # noqa: E402

CONF = load("budgets.yaml")


def context(history, agent):
    budget = CONF["budgets"][agent]
    recent = history[-CONF["window_turns"]:]
    important = [t for t in history[:-CONF["window_turns"]] if t.get("tag") in CONF["keep_always"]]
    kept = important + recent
    while sum(tokens(t["text"]) for t in kept) > budget and important:
        important.pop(0)
        kept = important + recent
    return kept


if __name__ == "__main__":
    agent = sys.argv[1] if len(sys.argv) > 1 else "claims-assessor"
    history = jsonl("data/history/CLM-77540-conversation.jsonl")
    kept = context(history, agent)
    full = sum(tokens(t["text"]) for t in history)
    print(f"{len(history)} turns, {full:,} tokens; {agent} budget {CONF['budgets'][agent]:,}")
    print(f"kept {len(kept)} turns, {sum(tokens(t['text']) for t in kept):,} tokens: {[t['turn'] for t in kept]}")
    print("older turns kept for their tag:", [(t['turn'], t['tag']) for t in kept if t.get('tag')])
