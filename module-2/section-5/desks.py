"""Part 5: hierarchical desks. A chief routes by line of business; desks own their specialists."""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-1"))
sys.path.append(str(ROOT / "section-3"))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402
from hub import COORDINATOR as HUB_RULES  # noqa: E402
from hub import DESCRIPTIONS  # noqa: E402
from specialists import build_specialists  # noqa: E402

from common import claims  # noqa: E402
from common.clients import make_client  # noqa: E402
from common.tools import get_fnol, get_policy  # noqa: E402

DESCRIPTIONS.update({"glass": "Glass damage and replacement cost", "body": "Bodywork damage and repair cost",
                     "injury": "Personal injury exposure", "liability": "Third-party liability position",
                     "recovery": "Recovery from a liable third party", "subro": "Subrogation position"})


def _specialist(client, name, instructions, tools):
    return Agent(client=client, name=name, instructions=instructions, tools=tools)


def build_motor_specialists(client):
    return {"glass": _specialist(client, "glass", "Glass damage only: part, cost band, partner glazier. Two lines.", [get_fnol, get_policy]),
            "body": _specialist(client, "body", "Bodywork damage only; say 'none' if the FNOL reports none.", [get_fnol]),
            "injury": _specialist(client, "injury", "Personal injury exposure only; say 'none' if none reported.", [get_fnol]),
            "fraud": _specialist(client, "fraud", "Fraud red flags only, with evidence; say 'none' when there are none.", [get_fnol])}


def build_liability_specialists(client):
    return {"liability": _specialist(client, "liability", "Third-party liability position under the policy. Two lines.", [get_fnol, get_policy]),
            "recovery": _specialist(client, "recovery", "Is a third party liable? Recovery prospects in two lines.", [get_fnol]),
            "subro": _specialist(client, "subro", "Subrogation position in two lines.", [get_fnol, get_policy]),
            "fraud": _specialist(client, "fraud", "Fraud red flags only, with evidence; say 'none' when there are none.", [get_fnol])}


def build_desk(client, name, specialists):
    return Agent(client=client, name=name, instructions=HUB_RULES,
                 tools=[agent.as_tool(name=n, description=DESCRIPTIONS[n]) for n, agent in specialists.items()])


def build_chief(client):
    desks = {"property": build_desk(client, "property_desk", build_specialists(client)),
             "motor": build_desk(client, "motor_desk", build_motor_specialists(client)),
             "liability": build_desk(client, "liability_desk", build_liability_specialists(client))}
    chief = Agent(client=client, name="chief",
                  instructions=("Read the first notice of loss and route the claim to one desk: property (fire, storm, "
                                "flood, water at premises), motor (vehicle glass, body, injury), liability (third-party "
                                "claims, recovery). Always call a desk; never assess a claim yourself. Only a claim that "
                                "reports losses of two lines goes to two desks; reconcile their assessments by reporting "
                                "both figures, never by recomputing."),
                  tools=[desk.as_tool(name=name, description=f"{name} claims") for name, desk in desks.items()])
    return chief, desks


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        chief, desks = build_chief(client)
        print("tools per coordinator:", {"chief": len(desks), **{n: 4 for n in desks}})
        for claim in ("CLM-77412", "CLM-77460"):
            result = await chief.run(f"{claims.get_fnol(claim)}\n\nAssess claim {claim}.")
            routed = [c.name for m in result.messages for c in m.contents if getattr(c, "type", "") == "function_call"]
            print(f"\n{claim} -> {routed}\n{result.text[:600]}")


if __name__ == "__main__":
    asyncio.run(main())
