"""Part 2: contract diff on every pull request. FAIL, BLOCK or PASS, with the reasons.
Run: python section-2/contracts.py coverage-specialist 1.4.0 2.0.0   (or: <agent> <new>, compared with production)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from packaging.version import Version  # noqa: E402

from common.manifests import compatible, manifests, production, read  # noqa: E402


def contract(agent, version):
    return json.loads(read(f"contracts/{agent}/{version}.json"))


def consumers(agent):
    return {name: a["depends_on"][agent] for name, a in manifests().items() if agent in a.get("depends_on", {})}


def breaking(old, new):
    found = []
    for tool, spec in old["tools"].items():
        if tool not in new["tools"]:
            found.append(f"tool removed: {tool}")
            continue
        was = set(spec.get("required", []))
        now = set(new["tools"][tool].get("required", []))
        found += [f"{tool}: requires '{p}'" for p in now - was]
    before = old["output"]["properties"]
    after = new["output"]["properties"]
    for field, schema in before.items():
        if field not in after:
            found.append(f"output field removed: {field}")
        elif after[field].get("type") != schema.get("type"):
            found.append(f"output field retyped: {field}")
    return found


def verdict(agent, old_v, new_v):
    issues = breaking(contract(agent, old_v), contract(agent, new_v))
    if issues and Version(new_v).major == Version(old_v).major:
        return "FAIL", issues + ["breaking change needs a major"]
    pinned = [f"{c} pins {pin}" for c, pin in consumers(agent).items() if not compatible(new_v, pin)]
    return ("BLOCK" if pinned else "PASS"), issues + pinned


if __name__ == "__main__":
    agent, *versions = sys.argv[1:] or ["coverage-specialist", "1.4.0", "2.0.0"]
    old_v, new_v = versions if len(versions) == 2 else (production()[agent], versions[0])
    result, reasons = verdict(agent, old_v, new_v)
    print(f"{agent} {old_v} -> {new_v}: {result}")
    for reason in reasons:
        print("  -", reason)
    sys.exit(0 if result == "PASS" else 1)
