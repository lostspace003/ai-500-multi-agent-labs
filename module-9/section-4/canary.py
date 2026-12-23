"""Part 4: 5, 25, 50, 100 percent, five gates at every stage, quality first.
Run: python section-4/canary.py fraud-specialist 2.0.0   (metrics per stage from data/canary/<agent>-<version>.csv)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
import json  # noqa: E402

from common.manifests import RG, manifests, production, read, revision, run  # noqa: E402

STAGES = [(5, 24), (25, 4), (50, 4), (100, 0)]     # percent, hours
AGENT = sys.argv[1] if len(sys.argv) > 1 else "fraud-specialist"
SLO_MS = manifests()[AGENT]["slo_ms"]
GATES = {
    "quality": lambda c, b: c >= b - 0.03,
    "eval_score": lambda c, b: c >= 0.85,
    "error_rate": lambda c, b: c <= 2 * b,
    "p95_ms": lambda c, b: c <= 1.5 * SLO_MS,
    "task_success": lambda c, b: c >= 0.95}


def gate(canary, baseline):
    return [f"{k} {canary[k]} (production {baseline[k]})"
            for k, ok in GATES.items() if not ok(canary[k], baseline[k])]


def weights(app, stable, canary, percent):
    return ["az", "containerapp", "ingress", "traffic", "set",
            "--name", app, "--resource-group", RG, "--revision-weight",
            f"{stable}={100 - percent}", f"{canary}={percent}"]


def rollout(app, stable, canary, stages, baseline):
    for percent, hours in STAGES:
        print(f"\nstage {percent}% for {hours} h")
        run(weights(app, stable, canary, percent))
        failed = gate(stages[percent], baseline)
        if failed:
            print("   gate failed:", "; ".join(failed))
            run(weights(app, stable, canary, 0))
            return f"STOPPED at {percent}%: " + "; ".join(failed)
        print("   all five gates green")
    run(["az", "containerapp", "revision", "label", "add", "--name", app, "--resource-group", RG,
         "--label", "stable", "--revision", canary, "--yes"])
    return "PROMOTED"


if __name__ == "__main__":
    candidate = sys.argv[2] if len(sys.argv) > 2 else "2.0.0"
    baseline = json.loads(read(f"data/canary/{AGENT}-baseline.json"))
    stages = {int(r["stage_percent"]): {k: float(v) for k, v in r.items() if v and k not in ("stage_percent", "hours", "requests")}
              for r in csv.DictReader(read(f"data/canary/{AGENT}-{candidate}.csv").splitlines())}
    app = manifests()[AGENT]["container_app"]
    stable = revision(app, production()[AGENT])
    print(f"{AGENT}: {stable} (stable) against {revision(app, candidate)} (canary); quality = "
          f"{manifests()[AGENT]['eval']['quality_metric']}, SLO {SLO_MS} ms")
    print("\n" + rollout(app, stable, revision(app, candidate), stages, baseline))
