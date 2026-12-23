"""Part 6: detect contradictions (rule, judge), resolve (priority, consensus, synthesis), record for audit."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common import claims  # noqa: E402
from common.clients import CLAIM, TENANT, cosmos_db, make_client  # noqa: E402

decisions = cosmos_db.get_container_client("decisions")           # partition /tenant
EVIDENCE = claims.get_adjuster_report(CLAIM)
EVIDENCE_IDS = ["A-77412", "Q-77412", "ENG-77412"]
RECS = [
    {"agent": "repair_estimator", "action": "repair", "eur": 182000, "confidence": 7, "text": "Repair in place, 6 weeks, EUR 182,000 including BI."},
    {"agent": "replacement_specialist", "action": "replace", "eur": 310000, "confidence": 6, "text": "Replace the line, 9 weeks, EUR 310,000 including BI."},
    {"agent": "structural_engineer", "action": "total_loss", "eur": 340000, "confidence": 9, "text": "Heat damage to the oven shell and roof steel: the line is a total loss; repair is unsafe."},
]


async def detect(judge, recs):
    actions = {r["action"] for r in recs}
    high, low = max(r["eur"] for r in recs), min(r["eur"] for r in recs)
    spread = round((high - low) / high, 2)
    if len(actions) == 1 and spread <= 0.20:
        return None
    verdict = await judge.run(f"Evidence:\n{EVIDENCE}\n\nRecommendations:\n{json.dumps(recs, indent=1)}\n\n"
                              "Is there a contradiction? Which recommendation does the evidence support, and why? Five lines.")
    return {"actions": sorted(actions), "spread": spread, "judge": verdict.text}


async def resolve(synthesis, recs):
    safety = [r for r in recs if r["agent"] == "structural_engineer"]
    if safety:
        return "priority", safety[0]
    if len(recs) >= 3 and len({r["action"] for r in recs}) == 1:
        return "consensus", max(recs, key=lambda r: r["confidence"])
    text = (await synthesis.run(f"Evidence:\n{EVIDENCE}\n\nRecommendations:\n{json.dumps(recs, indent=1)}\n\n"
                                "Write one decision for the claims desk and state the disagreement in one line.")).text
    return "synthesis", {"agent": "synthesis", "text": text}


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        judge = Agent(client=client, name="judge", instructions="You check claim recommendations for contradictions against the evidence.")
        synthesis = Agent(client=client, name="synthesis", instructions="You write one actionable decision from several recommendations.")
        conflict = await detect(judge, RECS)
        print("conflict:", json.dumps(conflict, indent=1) if conflict else "none")
        method, decision = (await resolve(synthesis, RECS)) if conflict else ("agree", RECS[0])
        print(f"\nmethod: {method}\ndecision: {decision['text'][:400]}")
        decisions.upsert_item({"id": f"{CLAIM}-decision", "tenant": TENANT, "evidence": EVIDENCE_IDS, "recommendations": RECS,
                               "disagreement": conflict, "method": method, "decision": decision})
        print("\nrecorded: decisions/" + f"{CLAIM}-decision")


if __name__ == "__main__":
    asyncio.run(main())
