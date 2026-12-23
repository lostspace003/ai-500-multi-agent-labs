"""A handoff is a contract: typed fields, validated before the receiver starts."""
import json
from dataclasses import dataclass, field


class HandoffError(Exception):
    pass


@dataclass
class Handoff:
    task: str
    context: dict
    evidence: list = field(default_factory=list)
    constraints: dict = field(default_factory=dict)
    REQUIRED = ("claim", "policy", "currency", "repair_weeks")

    def validate(self):
        return [f for f in self.REQUIRED if self.context.get(f) is None]

    def prompt(self):
        return f"{self.task}\n\nContext: {json.dumps(self.context)}\nEvidence ids: {self.evidence}\nConstraints: {json.dumps(self.constraints)}"


async def hand_over(sender, receiver, handoff):
    missing = handoff.validate()
    if missing:
        print(f"rejected by {receiver.name}: missing {missing}")
        fix = await sender.run(f"Return only a JSON object with these fields for claim {handoff.context['claim']}: {missing}")
        try:
            handoff.context.update(json.loads(fix.text[fix.text.find('{'):fix.text.rfind('}') + 1]))
        except ValueError:
            pass
        if handoff.validate():
            raise HandoffError(f"sender {sender.name} cannot provide {handoff.validate()}")
        print("accepted after one retry")
    return await receiver.run(handoff.prompt())
