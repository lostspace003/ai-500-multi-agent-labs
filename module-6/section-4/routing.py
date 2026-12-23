"""Part 4: a registry of instances, a router that picks the healthy fastest one, and tool selection per claim.
Run: python section-4/routing.py [--probe]"""
import json
import sys
from pathlib import Path
from time import perf_counter

import httpx
from packaging.version import Version

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import read  # noqa: E402

REGISTRY = json.loads(read("data/registry.json"))
TARGET_MS, MAX_TOOLS, PROBE_EVERY_S = 500, 12, 15
CAPABILITIES = {"property": {"get_policy_wording", "get_repair_quote", "lookup_policyholder", "schedule_inspection"},
                "motor": {"get_policy_wording", "get_repair_quote", "lookup_policyholder"}}
AUTONOMY = {"full-auto": {"get_policy_wording", "get_repair_quote"},
            "supervised": {"get_policy_wording", "get_repair_quote", "lookup_policyholder", "schedule_inspection"}}


class NoHealthyInstance(Exception):
    pass


def compatible(offered, pin):           # "1.x" or "1.1.0": same major, offered at least the pin
    want, have = Version(pin.replace(".x", ".0")), Version(offered)
    return have.major == want.major and have >= want


def route(tool, pin="1.x", region=None):
    pool = [i for i in REGISTRY if i["tool"] == tool and compatible(i["version"], pin)
            and (region is None or i["region"] == region)]
    healthy = [i for i in pool if i["healthy"] and i["p95_ms"] is not None and i["p95_ms"] <= TARGET_MS]
    if not healthy:
        raise NoHealthyInstance(f"{tool}: no healthy instance under {TARGET_MS} ms in {[i['region'] for i in pool]}")
    return min(healthy, key=lambda i: (i["p95_ms"], i["p50_ms"]))


def select_tools(available, claim):     # what tools/list returned, filtered for this claim
    wanted = CAPABILITIES[claim["type"]] & AUTONOMY[claim["level"]]
    return [t for t in available if t["name"] in wanted][:MAX_TOOLS]


def probe(instance):                    # every PROBE_EVERY_S seconds, per instance, from the router
    started = perf_counter()
    try:
        ok = httpx.get(instance["endpoint"].replace("/mcp", "/health"), timeout=1.0).is_success
    except httpx.HTTPError:
        ok = False
    instance.update(healthy=ok, last_ms=round((perf_counter() - started) * 1000))
    return instance


if __name__ == "__main__":
    for tool in ("get_policy_wording", "get_repair_quote"):
        try:
            pick = route(tool)
            print(f"{tool:20} -> {pick['region']:20} v{pick['version']}  p95 {pick['p95_ms']} ms")
        except NoHealthyInstance as error:
            print(f"{tool:20} -> {error}")
    available = [{"name": n} for n in ("get_policy_wording", "get_repair_quote", "lookup_policyholder", "schedule_inspection")]
    for claim in ({"type": "motor", "level": "full-auto"}, {"type": "property", "level": "supervised"}):
        names = [t["name"] for t in select_tools(available, claim)]
        print(f"{claim['type']:9} {claim['level']:11} -> {len(names)} tools: {', '.join(names)}")
    if "--probe" in sys.argv:
        for instance in REGISTRY:
            print(probe(instance))
