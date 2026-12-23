"""Part 2: the flow calls back with the reviewer's decision; the agent resumes from its checkpoint.
Run: python section-2/resume.py data/callbacks/APR-0412.json"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

from common.util import load, write  # noqa: E402

NEXT = {"approve": "release payment", "reject": "return to the coverage specialist with the reason",
        "timeout": "apply the timeout rule (Part 3)"}

if __name__ == "__main__":
    callback = load(sys.argv[1] if len(sys.argv) > 1 else "data/callbacks/APR-0412.json")
    path = f"runs/checkpoints/{callback['approval_id']}.json"
    state = load(path)
    if state["status"] != "waiting":
        sys.exit(f"{callback['approval_id']} already {state['status']}: callback ignored")
    state.update(status=callback["decision"], reviewer=callback["reviewer"], decided_at=callback["decided_at"],
                 reason_code=callback["reason_code"], comment=callback["comment"])
    write(path, json.dumps(state, indent=1))
    print(f"{callback['approval_id']}: {callback['decision']} by {callback['reviewer']} at {callback['decided_at']}")
    print("resume at step", state["step"], "->", NEXT[callback["decision"]])
