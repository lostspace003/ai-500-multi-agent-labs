"""Part 4: cost per tenant and agent from usage and prices, reconciled with the Cost Management export.
Run: python section-4/chargeback.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402

from common.util import jsonl, load, rows, write  # noqa: E402

PRICES = load("data/usage/prices.json")
TOLERANCE = 0.02


def cost(u):
    p = PRICES["per_million_tokens"][u["model"]]
    return (u["tokens_in"] / 1e6 * p["input"] + u["tokens_out"] / 1e6 * p["output"]
            + u["cpu_seconds"] * PRICES["cpu_second"] + u["storage_ops"] / 1e4 * PRICES["storage_op_per_10k"])


def attribute(usage, *keys):
    out = defaultdict(float)
    for u in usage:
        out[tuple(u[k] for k in keys)] += cost(u)
    return out


if __name__ == "__main__":
    usage = jsonl("data/usage/2026-10.jsonl")
    by_tenant = attribute(usage, "tenant")
    attributed = sum(by_tenant.values())
    billed = sum(float(r["CostInBillingCurrency"]) for r in rows("data/usage/cost-management-2026-10.csv"))
    lines = ["tenant,eur,share"]
    for (tenant,), eur in sorted(by_tenant.items(), key=lambda kv: -kv[1]):
        print(f"{tenant:16} EUR {eur:>8,.0f}  {eur / attributed:.0%}")
        lines.append(f"{tenant},{eur:.2f},{eur / attributed:.4f}")
    print("\nby agent:", {a: round(v) for (a,), v in sorted(attribute(usage, "agent").items(), key=lambda kv: -kv[1])})
    gap = (billed - attributed) / billed
    print(f"\nattributed EUR {attributed:,.0f}; Cost Management EUR {billed:,.0f}; unattributed {gap:.1%} "
          f"-> {'RECONCILED' if abs(gap) <= TOLERANCE else 'INVESTIGATE'}")
    write("runs/chargeback-2026-10.csv", "\n".join(lines) + "\n")
