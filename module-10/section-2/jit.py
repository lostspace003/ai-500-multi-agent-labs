"""Part 2: just-in-time grants for sensitive actions, and the tool guard that checks them.
Run: python section-2/jit.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import csv  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402

from common.util import now, read  # noqa: E402

MAX_HOURS = 4


class Refused(Exception):
    pass


def approve(request):
    if not request["approver"]:
        raise Refused("not approved")
    if request["approver"] == request["requester"]:
        raise Refused("self-approval")
    if not 1 <= int(request["hours"]) <= MAX_HOURS:
        raise Refused(f"{request['hours']} h is outside 1-{MAX_HOURS} h")
    start = datetime.fromisoformat(request["approved_at"])
    return {"id": request["id"], "user": request["requester"], "claim": request["claim"],
            "action": request["action"], "from": start, "until": start + timedelta(hours=int(request["hours"]))}


def active(grants, user, claim, action, at):
    return next((g for g in grants if g["user"] == user and g["claim"] == claim and g["action"] == action
                 and g["from"] <= at < g["until"]), None)


def audit(user, claim, action, amount, grant):
    print(f"   audit: {user} {action} {claim} EUR {amount:,} under grant {grant['id']} until {grant['until']:%H:%M} ({now()})")


def release_payment(grants, user, claim, amount, at):
    grant = active(grants, user, claim, "payment_release", at)
    if not grant:
        raise Refused(f"no active grant for {user} on {claim} at {at:%H:%M}")
    audit(user, claim, "payment_release", amount, grant)
    return {"claim": claim, "amount_eur": amount, "status": "released"}


if __name__ == "__main__":
    grants = []
    print("requests")
    for request in csv.DictReader(read("data/jit-requests.csv").splitlines()):
        try:
            grant = approve(request)
            grants.append(grant)
            print(f"  {request['id']} GRANTED  {grant['user']:10} {grant['action']:16} {grant['claim']} "
                  f"{grant['from']:%H:%M}-{grant['until']:%H:%M}")
        except Refused as error:
            print(f"  {request['id']} REFUSED  {request['requester']:10} {request['action']:16} {request['claim']}: {error}")
    print("\npayment attempts")
    for attempt in csv.DictReader(read("data/payment-attempts.csv").splitlines()):
        at = datetime.fromisoformat(attempt["at"])
        try:
            print("  ", release_payment(grants, attempt["user"], attempt["claim"], int(attempt["amount_eur"]), at))
        except Refused as error:
            print(f"   REFUSED: {error}")
