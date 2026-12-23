"""Part 3: storm week replayed. Retries inside a 500 ms budget, never on 400, and a circuit breaker per dependency.
Run: python section-3/resilience.py [budget_ms]"""
import random
import sys
from time import perf_counter, sleep

RETRY_ON, ATTEMPTS = {429, 503}, 3
BUDGET_MS = int(sys.argv[1]) if len(sys.argv) > 1 else 500


class ToolError(Exception):
    def __init__(self, status, detail=""):
        super().__init__(f"{status} {detail}".strip())
        self.status = status


class FlakyPartner:
    """The repair network during storm week: a scripted answer per call attempt."""
    SCRIPT = [503, 200, 429, 200, 400, "slow"] + [503] * 9 + [200]
    REASON = {503: "service unavailable", 429: "too many requests", 400: "unknown claim number"}

    def __init__(self):
        self.calls = 0

    def quote(self, claim, timeout):
        answer = self.SCRIPT[min(self.calls, len(self.SCRIPT) - 1)]
        self.calls += 1
        if answer == "slow":                               # 800 ms against a 500 ms target
            if timeout < 0.8:
                sleep(timeout)
                raise ToolError(504, f"timeout after {timeout * 1000:.0f} ms")
            sleep(0.8)
        elif answer != 200:
            raise ToolError(answer, self.REASON[answer])
        return {"claim": claim, "quote_eur": 289_000, "source": "repair-network"}


def call(fn, **args):
    """Retry only the transient codes, with backoff and jitter, inside one budget for the whole call."""
    started, delay = perf_counter(), 0.2
    for attempt in range(1, ATTEMPTS + 1):
        left = BUDGET_MS / 1000 - (perf_counter() - started)
        try:
            return fn(**args, timeout=max(left, 0.01))
        except ToolError as error:
            print(f"   attempt {attempt}: {error}")
            if error.status not in RETRY_ON or attempt == ATTEMPTS:
                raise
            sleep(min(delay + random.uniform(0, 0.1), max(left, 0)))
            delay *= 2


class Breaker:
    def __init__(self, threshold=5, open_for=30.0):
        self.failures, self.opened_at = 0, None
        self.threshold, self.open_for = threshold, open_for

    def state(self):
        if self.opened_at is None:
            return "closed"
        return "open" if perf_counter() - self.opened_at < self.open_for else "half-open"

    def guard(self, fn, fallback):
        if self.state() == "open":
            return fallback("open")                        # fail fast
        try:                                               # closed, or the half-open probe
            result = fn()
            self.failures, self.opened_at = 0, None
            return result
        except ToolError:
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = perf_counter()
            return fallback("failed")


def fallback(reason):
    return {"quote_eur": None, "band_eur": [180_000, 310_000], "flag": "quote pending", "fallback": reason}


if __name__ == "__main__":
    partner, breaker = FlakyPartner(), Breaker(open_for=2.0)   # 2 s here so you can watch it close; 30 s in production
    print(f"budget {BUDGET_MS} ms · retry on {sorted(RETRY_ON)} · breaker opens after {breaker.threshold}, open for {breaker.open_for} s")
    for n in range(1, 13):
        print(f"\ncall {n}  breaker={breaker.state()}")
        started = perf_counter()
        result = breaker.guard(lambda: call(partner.quote, claim="CLM-77412"), fallback)
        print(f"   {(perf_counter() - started) * 1000:6.0f} ms  {result}")
        sleep(0.4)
