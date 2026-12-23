"""Part 2: build the Teams card, save the agent's state, and send the approval request to Power Automate.
Run: python section-2/request.py ACT-0412      (APPLY=1 posts to FLOW_URL)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
import os  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402

from common.util import load, read, rows, write  # noqa: E402

SUMMARIES = {"ACT-0412": "Storm damage reported 42 days after the event; the wording requires notice within 30 days. "
                         "The policyholder was in hospital (letter attached). Coverage specialist proposes payment."}


def card(action, approval_id, reason, due):
    values = {"action": action["action"], "claim": action["claim"], "amount": f"{float(action['amount_eur']):,.0f}",
              "reason": reason, "confidence": action["confidence"], "due": due, "approval_id": approval_id,
              "trace_id": f"trace-{action['claim'].lower()}", "summary": SUMMARIES.get(action["action_id"], "")}
    text = read("cards/approval-card.json")
    for key, value in values.items():
        text = text.replace("${" + key + "}", str(value))
    return json.loads(text)


if __name__ == "__main__":
    action_id = sys.argv[1] if len(sys.argv) > 1 else "ACT-0412"
    action = next(a for a in rows("data/actions-2026-11.csv") if a["action_id"] == action_id)
    approval_id = "APR-" + action_id.split("-")[1]
    due = (datetime(2026, 11, 18, 9, 12, tzinfo=timezone.utc) + timedelta(hours=4)).isoformat().replace("+00:00", "Z")
    body = {"approval_id": approval_id, "card": card(action, approval_id, "policy exception", due),
            "reviewers": "claims-handlers-hansa", "callback_url": os.environ.get("CALLBACK_URL", "https://claims.larkspur.example/approvals/callback"), "due": due}
    # The agent does not wait in memory: it saves where it stopped and ends the turn.
    state = {"approval_id": approval_id, "action": action, "status": "waiting", "step": "payment-release", "due": due}
    write(f"runs/checkpoints/{approval_id}.json", json.dumps(state, indent=1))
    write(f"runs/outbox/{approval_id}.json", json.dumps(body, indent=1))
    print(f"{approval_id}: card with {len(body['card']['body'])} blocks, due {due}")
    print(f"checkpoint runs/checkpoints/{approval_id}.json  status=waiting")
    if os.environ.get("APPLY") == "1":
        import requests
        r = requests.post(os.environ["FLOW_URL"], json=body, timeout=30)
        print("posted to Power Automate:", r.status_code)
    else:
        print("APPLY=0: request written to runs/outbox; set APPLY=1 and FLOW_URL to post it")
