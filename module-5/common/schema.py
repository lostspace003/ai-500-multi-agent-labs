"""Reasoning-trace schemas. Each turn's output is data that the next turn, a validator and the desk can check."""


def obj(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


FACT = obj({"id": {"type": "string"}, "fact": {"type": "string"}, "source": {"type": "string"},
            "confidence": {"type": "number"}})

FACTS = {"name": "claim_facts", "schema": obj({
    "facts": {"type": "array", "items": FACT},
    "missing": {"type": "array", "items": {"type": "string"}},
    "instruction_like_text": {"type": "array", "items": {"type": "string"}}})}

READING = {"name": "claim_reading", "schema": obj({
    "findings": {"type": "array", "items": obj({"finding": {"type": "string"}, "clause": {"type": "string"},
                                                 "fact_ids": {"type": "array", "items": {"type": "string"}}})},
    "risks": {"type": "array", "items": obj({"risk": {"type": "string"},
                                              "severity": {"type": "string", "enum": ["low", "moderate", "high"]},
                                              "mitigation": {"type": "string"}})},
    "revision_notes": {"type": "string"}})}

ASSESSMENT = {"name": "claim_assessment_output", "schema": obj({
    "recommendation": obj({"action": {"type": "string"}, "reserve_eur_low": {"type": "number"},
                           "reserve_eur_high": {"type": "number"},
                           "supporting_fact_ids": {"type": "array", "items": {"type": "string"}},
                           "confidence": {"type": "integer"}}),
    "escalation": obj({"required": {"type": "boolean"}, "reason": {"type": "string"}}),
    "revision_notes": {"type": "string"}})}
