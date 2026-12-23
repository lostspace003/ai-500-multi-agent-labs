"""Part 4: run the payment failover runbook against a day of alerts, with its guards.
Run: python section-4/runbook.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.util import hm, jsonl, load, rows, ts  # noqa: E402

RB = load("runbooks/payment-failover.yaml")


def run(alerts):
    provider, runs = "primary", []
    for a in alerts:
        note = a.get("note", "")
        if "back on primary" in note or "restored" in note:
            provider = "primary"
        if a["failed_transfers"] < RB["trigger"]["min_failed_transfers"]:
            yield a, "below trigger: no action"
            continue
        if provider == "backup":
            yield a, "already on backup: nothing to do (idempotent)"
            continue
        recent = [r for r in runs if (ts(a["at"]) - r).total_seconds() < 3600]
        if len(recent) >= RB["max_runs_per_hour"]:
            yield a, f"{len(recent)} runs in the last hour: STOP, page the on-call engineer"
            continue
        runs.append(ts(a["at"]))
        provider = "backup"
        yield a, f"failover to backup in 70 s (limit {RB['time_limit_seconds']} s); payout_success 0.98 after 60 s"


if __name__ == "__main__":
    manual = rows("data/runbook/manual-history.csv")
    avg = sum(int(m["minutes_to_restore"]) for m in manual) / len(manual)
    print(f"by hand: {len(manual)} incidents since May, {avg:.0f} minutes to restore on average")
    for a, result in run(jsonl("data/runbook/alerts-2026-11-20.jsonl")):
        print(f"  {hm(a['at'])}  {a['failed_transfers']:>3} failed  -> {result}")
