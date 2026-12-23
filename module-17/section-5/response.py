"""Part 5: read the on-call chat export, rebuild roles, decisions and updates, and check them against the targets.
Run: python section-5/response.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import re  # noqa: E402

from common.util import load, read  # noqa: E402

R = load("incident/roles.yaml")
LINE = re.compile(r"^(\d\d):(\d\d) ([^:]+): (.*)$")


def minutes(h, m):
    return int(h) * 60 + int(m)


if __name__ == "__main__":
    lines = [LINE.match(x) for x in read("data/incident/INC-0412-oncall-chat.txt").splitlines()]
    events = [(minutes(m[1], m[2]), m[3], m[4]) for m in lines if m]
    start = events[0][0]
    roles = {e[2].split()[0]: e[1] for e in events if "commander" in e[2] or "technical lead" in e[2]}
    decisions = [e for e in events if e[2].startswith("Decision")]
    updates = [e for e in events if "update" in e[2].lower() and "Lind" in e[1]]
    resolved = next(e for e in events if "resolved at" in e[2])
    fmt = lambda t: f"{t // 60:02d}:{t % 60:02d}"  # noqa: E731
    print(f"alert {fmt(start)}, commander named after {events[1][0] - start} min")
    print("decisions:", [f"{fmt(t)} {text}" for t, _, text in decisions])
    gaps = [b[0] - a[0] for a, b in zip([(start,)] + updates, updates)]
    print(f"broker updates at {[fmt(t) for t, _, _ in updates]}; longest gap {max(gaps)} min (P2 target {R['updates']['P2']})")
    took = resolved[0] - start
    print(f"resolved {fmt(resolved[0])}: {took} minutes after the alert (target {R['service_target_minutes']})")
