"""Part 6: the dependency graph, semver compatibility, and a retirement that API Center records.
Run: python section-6/governance.py"""
import json
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from packaging.version import Version

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import env, read  # noqa: E402

CONSUMERS = json.loads(read("data/consumers.json"))   # agent -> {tool: pinned version}, built from deployments


class Blocked(Exception):
    pass


def graph(tool):
    by_version = defaultdict(list)
    for agent, pins in CONSUMERS.items():
        if tool in pins:
            by_version[pins[tool]].append(agent)
    by_version.setdefault("0.9.0", [])                   # deployed, nobody pinned
    return by_version


def compatible(offered, pin):           # "1.x" or "1.1.0": same major, offered at least the pin
    want, have = Version(pin.replace(".x", ".0")), Version(offered)
    return have.major == want.major and have >= want


def apic(*args):
    """az apic ... when API_CENTER_NAME is set; otherwise print the command (dry run)."""
    command = ["az", "apic", *args, "--resource-group", env("AZURE_RESOURCE_GROUP", "rg-ai500"),
               "--service-name", env("API_CENTER_NAME") or "<api-center>"]
    if env("API_CENTER_NAME"):
        az = shutil.which("az") or "az"                   # az.cmd on Windows: a bare "az" is not found
        done = subprocess.run([az, *command[1:]], capture_output=True, text=True)
        if done.returncode:
            print("   az apic failed:", (done.stderr.strip().splitlines() or ["?"])[-1])
            print("   (run section-6/apic-register.sh first, so the API and its versions exist)")
            return False
    else:
        print("   dry run:", " ".join(command))
    return True


def retire(tool, version):
    users = graph(tool).get(version, [])
    if users:
        raise Blocked(f"{tool} {version}: {len(users)} consumers still pinned ({', '.join(users[:3])}, ...)")
    if apic("api", "version", "update", "--api-id", "larkspur-claims-tools", "--version-id", version.replace(".", "-"),
            "--lifecycle-stage", "retired"):
        print(f"   {tool} {version} retired")


if __name__ == "__main__":
    tool = "get_repair_quote"
    print(f"{tool} · consumers by version")
    for version, agents in sorted(graph(tool).items(), key=lambda kv: Version(kv[0])):
        print(f"   {version:8} {len(agents):3} consumers")
    print("\ncompatibility of offered versions with every pin")
    for offered in ("1.0.0", "1.1.0", "2.0.0"):
        broken = [a for a, pins in CONSUMERS.items() if tool in pins and not compatible(offered, pins[tool])]
        print(f"   {offered}: {len(CONSUMERS) - len(broken)} ok, {len(broken)} break")
    for version in ("0.9.0", "1.0.0"):
        print(f"\nretire {tool} {version}")
        try:
            retire(tool, version)
        except Blocked as error:
            print("   BLOCKED:", error)
