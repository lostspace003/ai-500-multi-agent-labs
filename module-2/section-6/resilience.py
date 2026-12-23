"""Part 6: retries with backoff, a circuit breaker per specialist, a fallback, and a dead letter."""
import asyncio
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-1"))
from agent_framework.exceptions import ChatClientException  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402
from openai import APIConnectionError, InternalServerError, RateLimitError  # noqa: E402
from specialists import build_specialists  # noqa: E402

from common import claims  # noqa: E402
from common.clients import make_client  # noqa: E402

TRANSIENT = (RateLimitError, APIConnectionError, InternalServerError)
RETRYABLE = (ChatClientException, *TRANSIENT)   # the framework wraps SDK errors
FAIL_RATE = float(os.environ.get("FRAUD_FAIL_RATE", "0"))        # simulate a 429 storm on the fraud specialist
OUT = ROOT / "data" / "out"


def is_transient(exc):
    return isinstance(exc, TRANSIENT) or isinstance(exc.__cause__, TRANSIENT)


class Simulated429(RateLimitError):
    def __init__(self):
        Exception.__init__(self, "simulated 429")
        self.status_code, self.body, self.response, self.message = 429, None, None, "simulated 429"


class Breaker:
    """closed -> open after 3 consecutive failures -> half-open after 60 s (one trial call)."""

    def __init__(self, failures=3, open_for=60):
        self.count, self.opened_at, self.failures, self.open_for = 0, None, failures, open_for

    def allow(self):
        return self.opened_at is None or time.monotonic() - self.opened_at >= self.open_for

    def record(self, ok):
        self.count = 0 if ok else self.count + 1
        if ok:
            self.opened_at = None
        elif self.count >= self.failures:
            self.opened_at = time.monotonic()

    @property
    def state(self):
        return "closed" if self.opened_at is None else ("half-open" if self.allow() else "open")


breakers = {"fraud": Breaker()}


async def call_with_retry(agent, prompt, attempts=3):
    for n in range(attempts):
        try:
            if agent.name == "fraud" and random.random() < FAIL_RATE:
                raise Simulated429()
            return await agent.run(prompt)
        except RETRYABLE as exc:
            if not is_transient(exc):
                raise
            print(f"    {agent.name}: {type(exc).__name__} (attempt {n + 1}/{attempts})")
            if n == attempts - 1:
                raise
            await asyncio.sleep(2 ** n + random.random())              # 1, 2, 4 s with jitter


def dead_letter(claim, reason):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "dead-letter.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"claim": claim, "reason": reason, "at": datetime.now(timezone.utc).isoformat()}) + "\n")
    return claim, f"HOLD: {reason}"


async def assess(claim, specialists):
    fraud = specialists["fraud"]
    if not breakers["fraud"].allow():
        return dead_letter(claim, "fraud breaker open; fail fast")
    try:
        note = await call_with_retry(fraud, f"Screen claim {claim} for fraud red flags.")
        breakers["fraud"].record(ok=True)
    except RETRYABLE as exc:
        breakers["fraud"].record(ok=False)
        return dead_letter(claim, f"fraud unavailable: {type(exc).__name__}; breaker {breakers['fraud'].state}")
    return claim, f"fraud screened: {note.text[:80]}"


async def main():
    async with AzureCliCredential() as credential:
        specialists = build_specialists(make_client(credential))
        rows = claims.storm_batch()
        results = [await assess(row["claim_id"], specialists) for row in rows]   # one claim at a time: the breaker sees each failure
        held = [r for r in results if r[1].startswith("HOLD")]
        for claim, verdict in results:
            print(f"{claim}  {verdict}")
        print(f"\n{len(results) - len(held)} processed, {len(held)} held, 0 lost -> {OUT / 'dead-letter.jsonl'}")


if __name__ == "__main__":
    asyncio.run(main())
