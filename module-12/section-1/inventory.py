"""Part 1: one inventory of every agent revision: traffic, requests, errors, cost; zombies found.
Run: python section-1/inventory.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402

from common.util import load, rows  # noqa: E402


def inventory():
    revs = load("data/inventory/revisions.json")
    reqs = {(r["agent"], r["version"]): r for r in rows("data/inventory/requests-2026-10.csv")}
    cost = defaultdict(float)
    for c in rows("data/inventory/cost-2026-10.csv"):
        cost[(c["tag_agent"], c["tag_version"])] += float(c["CostInBillingCurrency"])
    items = []
    for r in revs:
        key = (r["app"], r["version"])
        q = reqs.get(key, {"requests": "0", "errors": "0"})
        items.append({"agent": r["app"], "version": r["version"], "model": r["model"], "traffic": r["trafficWeight"],
                      "replicas": r["replicas"], "requests": int(q["requests"]), "errors": int(q["errors"]),
                      "cost_eur": cost[key]})
    return items, sum(float(c["CostInBillingCurrency"]) for c in rows("data/inventory/cost-2026-10.csv"))


def zombies(items):
    """Active, consuming replicas and money, with no traffic and no requests."""
    return [i for i in items if i["traffic"] == 0 and i["requests"] == 0 and i["replicas"] > 0]


if __name__ == "__main__":
    items, total = inventory()
    print(f"{'agent':22} {'version':8} {'model':11} {'traffic':>7} {'requests':>9} {'errors':>7} {'EUR':>7}")
    for i in sorted(items, key=lambda i: (i["agent"], i["version"])):
        print(f"{i['agent']:22} {i['version']:8} {i['model']:11} {i['traffic']:>6}% {i['requests']:>9,} {i['errors']:>7} {i['cost_eur']:>7,.0f}")
    z = zombies(items)
    zc = sum(i["cost_eur"] for i in z)
    print(f"\nzombies: {len(z)} revisions, EUR {zc:,.0f} of {total:,.0f} ({zc / total:.1%})")
    for i in z:
        print(f"  {i['agent']} {i['version']}: {i['replicas']} replicas, {i['model']}")
    low = [i for i in items if i["traffic"] > 0 and i["requests"] < 10]
    print("retirement candidates (< 10 requests a month):", [f"{i['agent']} {i['version']}" for i in low])
