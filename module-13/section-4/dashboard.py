"""Part 4: the dashboard tiles from one day of agent operations: latency split, errors, tokens, by agent and tier.
Run: python section-4/dashboard.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402
from statistics import quantiles  # noqa: E402

from common.util import rows  # noqa: E402


def p95(values):
    return quantiles(values, n=20)[18] if len(values) > 1 else values[0]


def by(data, key):
    groups = defaultdict(list)
    for r in data:
        groups[r[key]].append(r)
    return groups


if __name__ == "__main__":
    data = rows("data/agent-ops-2026-11-03.csv")
    print(f"{'agent':20} {'calls':>5} {'p95 s':>6} {'llm':>5} {'tool':>5} {'proc':>5} {'err%':>5} {'tokens':>7}")
    for agent, rs in sorted(by(data, "agent").items()):
        total = [int(r["llm_ms"]) + int(r["tool_ms"]) + int(r["processing_ms"]) for r in rs]
        part = {k: sum(int(r[k]) for r in rs) / sum(total) for k in ("llm_ms", "tool_ms", "processing_ms")}
        errors = sum(r["status"] == "error" for r in rs) / len(rs)
        tokens = sum(int(r["tokens"]) for r in rs) / len(rs)
        print(f"{agent:20} {len(rs):>5} {p95(total) / 1000:>6.1f} {part['llm_ms']:>5.0%} {part['tool_ms']:>5.0%} "
              f"{part['processing_ms']:>5.0%} {errors:>5.1%} {tokens:>7.0f}")
    print("\nerrors by category:", {k: len(v) for k, v in by([r for r in data if r["status"] == "error"], "error_category").items()})
    print("calls by tier:", {k: len(v) for k, v in by(data, "tier").items()})
