"""Part 6: write the blameless postmortem from the timeline and the actions, and check the actions are tracked.
Run: python section-6/postmortem.py [today]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from datetime import date  # noqa: E402

from common.util import rows, write  # noqa: E402

TODAY = date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2026-12-05")

TIMELINE = [("03:15", "damage-specialist 2.6.1 released: localised amounts for Nordwest"),
            ("03:17", "first AMOUNT_FORMAT error from the payment API"),
            ("03:30", "peak of failed Nordwest payouts"),
            ("03:47", "alert P2 (60-minute window)"),
            ("04:02", "replay shows the prompt change"),
            ("04:12", "rollback to 2.6.0"),
            ("04:30", "resolved; 66 payouts re-sent and paid")]

if __name__ == "__main__":
    actions = rows("data/postmortem/actions.csv")
    md = ["# Postmortem INC-0412: Nordwest payouts rejected", "",
          "Blameless: the release pipeline allowed a format change the payment API could not accept.", "",
          "## Impact", "66 Nordwest payouts failed between 03:17 and 04:12; all paid by 04:26. 43 minutes from alert to resolution.", "",
          "## Timeline (UTC)"] + [f"- {t} {e}" for t, e in TIMELINE] + ["",
          "## Root cause", "Prompt 2.6.1 told the damage specialist to write amounts German style for Nordwest; "
          "the payment API requires a dot as decimal separator. No contract test covered amounts.", "",
          "## Actions", "| id | action | owner | due | status |", "|---|---|---|---|---|"]
    md += [f"| {a['id']} | {a['action']} | {a['owner']} | {a['due']} | {a['status']} |" for a in actions]
    write("runs/postmortem-INC-0412.md", "\n".join(md) + "\n")
    print("runs/postmortem-INC-0412.md written")
    for a in actions:
        late = a["status"] != "done" and date.fromisoformat(a["due"]) < TODAY
        print(f"  {a['id']} {a['status']:5} due {a['due']}  {'OVERDUE ' if late else ''}{a['action'][:60]}")
    print("recurrences:")
    for r in rows("data/postmortem/recurrences.csv"):
        print(f"  {r['incident']} {r['date']}  {r['minutes_to_restore']:>4} min  {r['how']}")
