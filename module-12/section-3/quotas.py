"""Part 3: one storm hour replayed without and with tenant tiers and separate pools.
Run: python section-3/quotas.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter, defaultdict  # noqa: E402

from common.util import jsonl, load  # noqa: E402

CONF = load("tiers.yaml")


def replay(events, tiers=True):
    """Tokens per minute against pool capacity; with tiers, each tenant has an hourly token budget
    and batch work goes to the batch pool."""
    used_hour, throttled = defaultdict(int), Counter()
    by_minute = defaultdict(list)
    for e in events:
        by_minute[e["minute"]].append(e)
    for minute in sorted(by_minute):
        load_pool = defaultdict(int)
        for e in by_minute[minute]:
            pool = "batch" if tiers and e.get("kind", "").startswith("batch") else e["pool"]
            if tiers:
                budget = CONF["tiers"][CONF["tenants"][e["tenant"]]]["tokens_per_hour"]
                if used_hour[e["tenant"]] + e["tokens"] > budget:
                    throttled[e["tenant"]] += e["requests"]
                    continue
            load_pool[pool] += e["tokens"]
            used_hour[e["tenant"]] += e["tokens"]
        for pool, tokens in load_pool.items():
            capacity = CONF["pools"][pool]["tokens_per_minute"]
            if tokens > capacity:                                   # everyone in the pool gets 429s, proportionally
                over = (tokens - capacity) / tokens
                for e in by_minute[minute]:
                    if ("batch" if tiers and e.get("kind", "").startswith("batch") else e["pool"]) == pool:
                        throttled[e["tenant"]] += round(e["requests"] * over)
    return throttled


if __name__ == "__main__":
    events = jsonl("data/storm/2026-10-21-hour.jsonl")
    print("throttled without tiers (one shared pool):", dict(replay(events, tiers=False)))
    print("throttled with tiers and pools:     ", dict(replay(events, tiers=True)))
