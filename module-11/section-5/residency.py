"""Part 5: every model call and store checked against the tenant's residency.
Run: python section-5/residency.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

import yaml  # noqa: E402

from common.util import jsonl, read  # noqa: E402

CONFIG = yaml.safe_load(read("residency.yaml"))
ALLOWED = {zone: set(regions) for zone, regions in CONFIG["regions"].items()}


def in_zone(deployment, zone):
    d = CONFIG["deployments"][deployment]
    return d["region"] in ALLOWED[zone] and d["zone"] == zone     # a Global deployment may process anywhere


def calls_outside(calls):
    bad = Counter()
    for c in calls:
        zone = CONFIG["tenants"][c["tenant"]]["residency"]
        if not in_zone(c["deployment"], zone):
            bad[(c["tenant"], c["agent"], c["deployment"])] += 1
    return bad


def fallback(primary, zone):
    model = CONFIG["deployments"][primary]["model"].split("-mini")[0]      # same model family, never Global
    return next(d for d, v in CONFIG["deployments"].items()
                if d != primary and in_zone(d, zone) and v["model"].startswith(model))


def stores_outside():
    issues = []
    for name, s in CONFIG["stores"].items():
        for key in ("region", "failover", "paired"):
            if key in s and s[key] not in ALLOWED["EU"] and not s[key].startswith("germany"):
                issues.append(f"{name}: {key} {s[key]} outside EU")
    return issues


if __name__ == "__main__":
    calls = jsonl("data/calls/2026-10-16.jsonl")
    bad = calls_outside(calls)
    print(f"{len(calls)} model calls on 2026-10-16; outside residency: {sum(bad.values())}")
    for (tenant, agent, dep), n in sorted(bad.items()):
        d = CONFIG["deployments"][dep]
        print(f"  {tenant:9} {agent:20} {dep} ({d['type']}, {d['region']}): {n} calls")
    print("stores:", stores_outside() or "all in EU regions")
    print("deployments allowed for EU tenants:", [d for d in CONFIG["deployments"] if in_zone(d, "EU")])
    print("fallback for gpt-5.4-gwc:", fallback("gpt-5.4-gwc", "EU"))
