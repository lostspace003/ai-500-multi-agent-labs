"""Part 5: every tool result validated (schema, range, freshness, provenance); a fallback chain in order.
Run: python section-5/validation.py"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter

from pydantic import BaseModel, ConfigDict, Field, ValidationError

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import read  # noqa: E402

SECONDARY = "germanywestcentral"
CACHE = {}


def now():
    return datetime.now(timezone.utc)


class ToolError(Exception):
    pass


class Stale(Exception):
    pass


class Unavailable(Exception):
    pass


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid")       # 1 · shape: unknown fields rejected
    claim: str
    quote_eur: int = Field(ge=0, le=2_000_000)      # 2 · range
    issued_at: datetime
    source: str


def validate(raw, instance, ms, step):
    quote = Quote.model_validate(raw)
    if now() - quote.issued_at > timedelta(hours=24):
        raise Stale(f"issued {quote.issued_at:%Y-%m-%d}")  # 3 · freshness
    return {**quote.model_dump(mode="json"),        # 4 · provenance
            "provenance": {"tool": "get_repair_quote", "step": step, "instance": instance, "latency_ms": ms}}


def degraded(claim):
    return {"claim": claim, "quote_eur": None, "flag": "quote pending", "escalate": True,
            "provenance": {"tool": "get_repair_quote", "step": "degraded", "instance": None, "latency_ms": 0}}


# --- a fake partner so that each scenario stops at a different step -------------------------------------------
FRESH = {"claim": "CLM-77412", "quote_eur": 289_000, "issued_at": (now() - timedelta(hours=3)).isoformat(), "source": "repair-network"}
MARCH = {**FRESH, "quote_eur": 182_000, "issued_at": "2026-03-14T09:30:00+00:00"}
WRONG = {**FRESH, "quote_eur": "182000", "approved": True}
SCENARIOS = {
    "good quote": {"primary": FRESH},
    "wrong shape": {"primary": WRONG, "secondary": FRESH},
    "stale quote": {"primary": MARCH, "secondary": FRESH},
    "both regions down": {"primary": None, "secondary": None, "cache": {**FRESH, "issued_at": (now() - timedelta(hours=30)).isoformat()}},
}


def fetch(step, scenario, claim):
    started = perf_counter()
    answer = SCENARIOS[scenario].get(step)
    if answer is None:
        raise ToolError(f"{step}: 503 service unavailable")
    return answer, {"primary": "swedencentral", "secondary": SECONDARY}.get(step, step), round((perf_counter() - started) * 1000 + 180)


def chain(claim, scenario):
    return [("primary", lambda: fetch("primary", scenario, claim)),
            ("secondary", lambda: fetch("secondary", scenario, claim)),
            ("cache", lambda: (CACHE.get(claim) or SCENARIOS[scenario].get("cache") or {}, "cache", 1)),
            ("degraded", lambda: None)]


def resilient_quote(claim, scenario):
    for step, attempt in chain(claim, scenario):
        try:
            if step == "degraded":
                return degraded(claim)
            result = validate(*attempt(), step=step)
            CACHE[claim] = {k: v for k, v in result.items() if k != "provenance"}
            return result
        except (ToolError, ValidationError, Stale) as error:
            reason = error.errors()[0]["msg"] if isinstance(error, ValidationError) else str(error)
            print(f"   fallback from {step}: {reason}")
    raise Unavailable(claim)


if __name__ == "__main__":
    for scenario in SCENARIOS:
        CACHE.clear()
        print(f"\n{scenario}")
        result = resilient_quote("CLM-77412", scenario)
        print("   result:", json.dumps(result))
