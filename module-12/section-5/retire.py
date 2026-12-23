"""Part 5: a retirement proposal checked and turned into a plan: pins, contracts, assets, evidence.
Run: python section-5/retire.py data/retirement/RET-2026-11.yaml"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from datetime import date  # noqa: E402

from common.util import load, rows, write  # noqa: E402

THRESHOLD = 10


def check(proposal):
    reqs = sum(int(r["requests"]) for r in rows("data/inventory/requests-2026-10.csv") if r["agent"] == proposal["agent"])
    consumers = load("data/retirement/consumers.json")[proposal["agent"]]
    contracts = [c["contract_until"] for c in consumers if c["contract_until"]]
    earliest = max(contracts) if contracts else date.today().isoformat()
    return {"requests": reqs, "eligible": reqs < THRESHOLD, "consumers": consumers, "earliest_retirement": earliest}


def plan(proposal, result):
    a = load("data/retirement/assets.json")[proposal["agent"]]
    return [f"announce: Deprecation now, Sunset {result['earliest_retirement']} to {', '.join(c['consumer'] for c in result['consumers'])}",
            f"edge: 410 Gone for unpinned callers; pinned callers served with a warning until {result['earliest_retirement']}",
            f"archive: traces container {a['traces_container']}, prompts and evals to cold storage (10 years)",
            f"dependencies: remove from {', '.join(a['dependants'])}; drop its edge to {', '.join(a['depends_on'])} in the Module 9 graph",
            f"identity: disable {a['identity']}, then delete after 30 days",
            f"compute: delete container app {a['container_app']} and deployment {a['deployment']}",
            f"operations: delete alerts {', '.join(a['alerts'])}; retire runbook {', '.join(a['runbooks'])}"]


if __name__ == "__main__":
    proposal = load(sys.argv[1] if len(sys.argv) > 1 else "data/retirement/RET-2026-11.yaml")
    result = check(proposal)
    print(f"{proposal['id']} {proposal['agent']} {proposal['version']}: {result['requests']} requests in October "
          f"-> {'eligible' if result['eligible'] else 'not eligible'} (threshold {THRESHOLD})")
    for c in result["consumers"]:
        print(f"  consumer {c['consumer']:22} pin {c['pin']:6} contract until {c['contract_until'] or '-'}")
    steps = plan(proposal, result)
    for i, s in enumerate(steps, 1):
        print(f"  {i}. {s}")
    write(f"runs/{proposal['id']}-plan.md", f"# {proposal['id']} · retire {proposal['agent']}\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)) + "\n")
