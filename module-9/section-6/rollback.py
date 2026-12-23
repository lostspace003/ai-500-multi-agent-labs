"""Part 6: an Azure Monitor alert becomes a rollback plan, scoped by the release record, ordered by the graph.
Run: python section-6/rollback.py data/alerts/damage-schema.json"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
import json  # noqa: E402
from statistics import mean  # noqa: E402

from common.manifests import RG, ROOT, manifests, read, revision, run, waves  # noqa: E402

TRIGGERS = {
    "eval": lambda m, b: m["eval_score"] < 0.95 * b["eval_score"],
    "errors": lambda m, b: m["error_rate"] > 2 * b["error_rate"],
    "latency": lambda m, b: m["p95_ms"] > 1.5 * b["slo_ms"],
    "schema": lambda m, b: m["schema_violations"] > 0.01}


def fired(metrics, baseline):
    return [n for n, t in TRIGGERS.items() if t(metrics, baseline)]


def scope(agent, releases):
    release = next(r for r in reversed(releases) if agent in r["agents"])
    targets = list(release["agents"]) if release["coordinated"] else [agent]
    return release, targets


def previous(name, release):
    return release["agents"][name]["from"]


def plan(agent, releases, agents):
    release, targets = scope(agent, releases)
    order = [n for wave in reversed(waves(agents)) for n in wave if n in targets]
    steps = [("traffic", n, previous(n, release)) for n in order]
    return release, steps + [("notify", "on-call"), ("issue", f"rollback {release['id']}")]


def window(agent):
    rows = list(csv.DictReader(read(f"data/metrics/{agent}.csv").splitlines()))
    return {k: mean(float(r[k]) for r in rows) for k in ("eval_score", "error_rate", "p95_ms", "schema_violations")}


if __name__ == "__main__":
    alert = json.loads((ROOT / (sys.argv[1] if len(sys.argv) > 1 else "data/alerts/damage-schema.json")).read_text(encoding="utf-8"))
    essentials = alert["data"]["essentials"]
    agent = alert["data"]["customProperties"]["agent"]
    condition = alert["data"]["alertContext"]["condition"]["allOf"][0]
    print(f"alert {essentials['alertRule']} at {essentials['firedDateTime']}: {condition['metricName']} "
          f"{condition['metricValue']} > {condition['threshold']}")
    metrics = window(agent)
    baseline = json.loads(read("data/baselines.json"))[agent]
    print("window:", {k: round(v, 4) for k, v in metrics.items()}, "\ntriggers:", fired(metrics, baseline))
    releases = [json.loads(line) for line in read("data/releases.jsonl").splitlines() if line.strip()]
    release, steps = plan(agent, releases, manifests())
    print(f"\nrelease {release['id']} ({'coordinated: ' + release.get('reason', '') if release['coordinated'] else 'single agent'})")
    lines = []
    for step in steps:
        if step[0] == "traffic":
            _, name, version = step
            rev = revision(name, version)
            run(["az", "containerapp", "ingress", "traffic", "set", "--name", name, "--resource-group", RG,
                 "--revision-weight", f"{rev}=100"])
            lines.append(f"- {name}: traffic back to {version} ({rev})")
        elif step[0] == "notify":
            print("   notify on-call (action group: larkspur-claims-oncall)")
        else:
            body = ROOT / "runs" / f"incident-{release['id']}.md"
            body.parent.mkdir(exist_ok=True)
            body.write_text(f"# Rollback of {release['id']}\n\nAlert: {essentials['alertRule']} at {essentials['firedDateTime']}\n"
                            f"Triggers: {', '.join(fired(metrics, baseline))}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
            run(["gh", "issue", "create", "--title", f"Rollback {release['id']}: {agent}", "--label", "incident",
                 "--body-file", str(body.relative_to(ROOT))])
