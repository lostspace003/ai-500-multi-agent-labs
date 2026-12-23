"""Structured outputs: facts, position, plan, score. Used as default_options={"response_format": ...} on Agent."""
def _schema(name, properties, required=None):
    return {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "properties": properties, "required": required or list(properties)}}}

FACTS = _schema("facts", {"insured": {"type": "string"}, "peril": {"type": "string"}, "location": {"type": "string"},
                          "loss_date": {"type": "string"}, "first_estimate_eur": {"type": "number"}})
POSITION = _schema("position", {"covered": {"type": "boolean"}, "section": {"type": "string"},
                                "deductible_eur": {"type": "number"}, "exclusions": {"type": "array", "items": {"type": "string"}}})
STEP = {"type": "object", "additionalProperties": False, "required": ["specialist", "input", "expected_output", "reason", "est_s", "est_tokens", "mark"],
        "properties": {"specialist": {"type": "string"}, "input": {"type": "string"}, "expected_output": {"type": "string"},
                       "reason": {"type": "string"}, "est_s": {"type": "number"}, "est_tokens": {"type": "number"},
                       "mark": {"type": "string", "enum": ["keep", "redo", "new"]}}}
PLAN = _schema("plan", {"steps": {"type": "array", "items": STEP}, "total_s": {"type": "number"}, "total_tokens": {"type": "number"}})
SCORE = _schema("score", {"score": {"type": "integer"}, "reasons": {"type": "array", "items": {"type": "string"}}})
