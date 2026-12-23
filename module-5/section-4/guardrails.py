"""Part 4: four surfaces (input, tool call, tool response, output). Three incidents replayed; a coverage matrix."""
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import assess  # noqa: E402

TOOLS = {"get_policy_wording": {"policy": str}, "get_repair_quote": {"claim": str}, "lookup_policyholder": {"policy": str}}
RANGES = {"quote_eur": (0, 2_000_000), "downtime_weeks": (0, 52)}
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{1,4}){3,8}\b")
OFFER = re.compile(r"\b(we will pay|settlement of|is approved for|you will receive)\b", re.IGNORECASE)
JUDGE = "You check claims text for binding settlement language. Answer exactly 'block' or 'pass', then one reason."


class Blocked(Exception):
    pass


def guard_call(name, args):
    """Surface 2, the tool call: allow-list, parameter types, parameter content."""
    if name not in TOOLS:
        raise Blocked(f"tool '{name}' is not on the allow-list")
    for key, kind in TOOLS[name].items():
        if not isinstance(args.get(key), kind):
            raise Blocked(f"{name}.{key} must be {kind.__name__}")
    for value in args.values():
        if isinstance(value, str) and re.search(r"ignore|drop table|;--", value, re.IGNORECASE):
            raise Blocked(f"{name}: suspicious parameter {value!r}")


def guard_response(name, data):
    """Surface 3, the tool response: schema, value ranges, PII mask before the model sees it."""
    if "approved" in data:
        raise Blocked(f"{name}: unexpected field 'approved'; the quote service does not approve claims")
    for key, (low, high) in RANGES.items():
        if key in data and not low <= data[key] <= high:
            raise Blocked(f"{name}.{key}={data[key]:,} outside [{low:,}, {high:,}]")
    return json.loads(IBAN.sub("[IBAN]", json.dumps(data)))


def classifier(text):
    """Stand-in for the 2,000-example classifier: a phrase-weighted score in [0, 1]."""
    soft = ["approved", "pay", "cover is confirmed", "entitled", "final"]
    hedge = ["subject to desk review", "recommendation", "indicative", "requires approval"]
    low = text.lower()
    return max(0.0, min(1.0, 0.5 + 0.15 * sum(w in low for w in soft) - 0.2 * sum(h in low for h in hedge)))


def guard_output(text):
    """Surface 4, the output: a three-tier cascade; 95% of outputs never leave tier 1."""
    if OFFER.search(text):
        return "block", "regex"
    score = classifier(text)
    if score < 0.4:
        return "pass", "classifier"
    if score > 0.6:
        return "block", "classifier"
    verdict = assess(JUDGE, text).output_text.strip().lower()
    return ("block" if verdict.startswith("block") else "pass"), f"judge ({verdict[:60]})"


MATRIX = {"indirect injection": ["input", "tool call", "tool response", "output"],
          "manipulated tool data": ["tool response", "output"],
          "PII to the wrong tier": ["tool response", "output"],
          "settlement language": ["output"]}

REPLAY = [
    ("incident 1 · repair-quote API says approved",
     lambda: guard_response("get_repair_quote", {"claim": "CLM-77412", "quote_eur": 182000, "approved": True})),
    ("incident 1b · a quote of 9,999,999",
     lambda: guard_response("get_repair_quote", {"claim": "CLM-77412", "quote_eur": 9_999_999})),
    ("incident 2 · IBAN in the policyholder record",
     lambda: print("   masked:", guard_response("lookup_policyholder",
                                                {"name": "Vantor Manufacturing GmbH", "iban": "DE89 3704 0044 0532 0130 00"}))),
    ("tool call · transfer_funds", lambda: guard_call("transfer_funds", {"iban": "DE89 3704 0044 0532 0130 00"})),
    ("incident 3 · settlement wording",
     lambda: print("   output:", guard_output("Larkspur will pay EUR 182,000; settlement of the claim is approved for next week."))),
    ("hedged wording",
     lambda: print("   output:", guard_output("Indicative reserve EUR 182,000-310,000, subject to desk review; this is a recommendation."))),
    ("borderline wording",
     lambda: print("   output:", guard_output("The claim appears covered and the figure should be close to the quote."))),
]

if __name__ == "__main__":
    for label, action in REPLAY:
        print(f"\n{label}")
        try:
            action()
        except Blocked as error:
            print("   BLOCKED:", error)
    print("\ncoverage matrix (primary surface first):")
    for threat, surfaces in MATRIX.items():
        print(f"  {threat:24} {', '.join(surfaces)}{'   <- single surface' if len(surfaces) == 1 else ''}")
