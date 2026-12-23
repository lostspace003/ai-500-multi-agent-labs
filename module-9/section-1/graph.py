"""Part 1: eight manifests, one graph. Run: python section-1/graph.py [agent]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.manifests import compatible, dependants, manifests, waves  # noqa: E402

if __name__ == "__main__":
    agents = manifests()
    print(f"{len(agents)} agents\n")
    for i, wave in enumerate(waves(agents), 1):
        print(f"wave {i}: " + ", ".join(f"{n} {agents[n]['version']}" for n in wave))
    print("\npins")
    problems = 0
    for name, agent in agents.items():
        for dep, pin in agent.get("depends_on", {}).items():
            ok = compatible(agents[dep]["version"], pin)
            problems += not ok
            print(f"  {name:22} -> {dep:22} {pin:6} {'ok' if ok else 'BROKEN: ' + agents[dep]['version']}")
    if len(sys.argv) > 1:
        changed = sys.argv[1]
        hit = dependants(agents, changed)
        print(f"\n{changed} changed: re-test {len(hit)} dependants: {', '.join(sorted(hit)) or 'none'}")
        print(f"untouched: {', '.join(sorted(set(agents) - hit - {changed}))}")
    sys.exit(1 if problems else 0)
