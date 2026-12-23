"""Agent cards: what an agent does, where it is, how healthy it is. Served at /.well-known/agent-card.json."""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AgentCard:
    name: str
    version: str
    url: str
    skills: list
    authentication: dict = field(default_factory=lambda: {"schemes": ["entra"]})
    health: dict = field(default_factory=lambda: {"status": "ok", "checkedAt": now()})
    limits: dict = field(default_factory=lambda: {"callsPerMinute": 60, "maxPayloadBytes": 2_000_000, "languages": ["de", "en"]})

    def to_json(self):
        return asdict(self)


CARDS = {
    "claims-assessor": AgentCard("claims-assessor", "1.4", "http://localhost:8101",
                                 [{"id": "assess-claim", "input": "FNOL", "output": "Assessment"}]),
    "fraud-screener": AgentCard("fraud-screener", "1.1", "http://localhost:8102",
                                [{"id": "screen-fraud", "input": "Assessment", "output": "Flags"}]),
    "repair-estimator": AgentCard("repair-estimator", "2.1", "http://localhost:8103",
                                  [{"id": "estimate-repair", "input": "DamageReport", "output": "Quote"}]),
    "rental-partner": AgentCard("rental-partner", "0.9", "http://localhost:8104",
                                [{"id": "book-replacement", "input": "VehicleLoss", "output": "Booking"}]),
}
CAPABILITY = {"claims-assessor": "assess", "fraud-screener": "fraud", "repair-estimator": "repair", "rental-partner": "rental"}
