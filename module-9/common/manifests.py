"""Agent manifests, the dependency graph, semver ranges, and a dry-run command runner."""
import json
import os
import shlex
import subprocess
from pathlib import Path

import yaml
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
for line in ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []:   # APPLY=1 in .env runs az / gh
    if "=" in line and not line.lstrip().startswith("#"):
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())      # a variable already set (the workflow) wins
APPLY = os.environ.get("APPLY", "0") == "1"
RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-ai500-prod")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def production():
    return json.loads(read("data/production.json"))


def manifests(root=ROOT / "agents"):
    found = {}
    for path in sorted(root.glob("*/agent.yaml")):
        agent = yaml.safe_load(path.read_text(encoding="utf-8"))
        found[agent["name"]] = agent
    return found


def waves(agents):
    deps = {n: set(a.get("depends_on", {})) for n, a in agents.items()}
    order, done = [], set()
    while len(done) < len(deps):
        ready = sorted(n for n, d in deps.items()
                       if n not in done and d <= done)
        if not ready:
            raise ValueError(f"cycle among {sorted(set(deps) - done)}")
        order.append(ready)
        done |= set(ready)
    return order


def dependants(agents, changed):
    hit, frontier = set(), {changed}
    while frontier:
        frontier = {n for n, a in agents.items()
                    if set(a.get("depends_on", {})) & frontier} - hit
        hit |= frontier
    return hit


def compatible(offered, pin):
    """'1.x' or '1.4.0': same major, and at least the pin."""
    want, have = Version(pin.replace(".x", ".0")), Version(offered)
    return have.major == want.major and have >= want


def revision(app, version):
    """agent-deploy.yml names revisions <app>--v1-2-1-r<run>; with APPLY=1 take the newest one of that version."""
    prefix = f"{app}--v{version.replace('.', '-')}"
    if not APPLY:
        return prefix
    query = f"sort_by([?starts_with(name, '{prefix}-r')], &properties.createdTime)[-1].name"
    out = subprocess.run(["az", "containerapp", "revision", "list", "--name", app, "--resource-group", RG,
                          "--query", query, "-o", "tsv"], capture_output=True, text=True, check=True)
    if not out.stdout.strip():
        raise SystemExit(f"no revision of {app} {version}")
    return out.stdout.strip()


def run(command):
    """Print the command; run it only with APPLY=1."""
    print("   $", " ".join(shlex.quote(c) for c in command))
    if APPLY:
        subprocess.run(command, check=True)
