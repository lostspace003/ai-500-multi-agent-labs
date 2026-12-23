"""Part 3: flow logs against the allowed paths; the rules generated from them.
Run: python section-3/flows.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
import json  # noqa: E402
from collections import Counter  # noqa: E402

import yaml  # noqa: E402

from common.util import read, write  # noqa: E402

NET = yaml.safe_load(read("network.yaml"))
ALLOWED = {(p["from"], p["to"]) for p in NET["paths"]}
AGENTS, STORES = set(NET["agents"]), set(NET["stores"])


def verdict(src, dst):
    if (src, dst) in ALLOWED:
        return "allowed"
    if src in AGENTS and dst in STORES:
        return "direct"
    return "lateral" if dst in AGENTS else "denied"


def check(flows):
    seen = Counter()
    for f in flows:
        seen[(f["source"], f["destination"], verdict(f["source"], f["destination"]))] += int(f["count"])
    return seen


def rules():
    return [{"name": f"allow-{a}-{b}", "source": a, "destination": b, "port": NET["port"].get(b, 443), "action": "Allow"}
            for a, b in sorted(ALLOWED)] + [{"name": "deny-all", "source": "*", "destination": "*", "action": "Deny"}]


if __name__ == "__main__":
    seen = check(csv.DictReader(read("data/flow-logs.csv").splitlines()))
    totals = Counter()
    for (src, dst, v), n in seen.items():
        totals[v] += n
    print(dict(totals))
    for (src, dst, v), n in sorted(seen.items(), key=lambda kv: kv[0][2]):
        if v != "allowed":
            print(f"  {v.upper():8} {src} -> {dst}: {n} flows")
    unused = sorted(ALLOWED - {(s, d) for s, d, _ in seen})
    if unused:
        print("allowed but unused:", unused)
    write("runs/rules.json", json.dumps(rules(), indent=1))
    print(f"\nruns/rules.json: {len(rules())} rules ({len(ALLOWED)} allow + deny-all)")
