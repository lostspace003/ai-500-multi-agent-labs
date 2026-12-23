"""Part 3: the same claims through 1, 3 and 6 agents; a judge scores each result."""
import asyncio
import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from agent_framework import Agent  # noqa: E402
from azure.identity.aio import AzureCliCredential  # noqa: E402

from common.clients import make_client  # noqa: E402
from common.executor import run_plan  # noqa: E402
from common.schemas import SCORE  # noqa: E402
from common.specialists import build  # noqa: E402

CONFIGS = {"1": ["generalist"],
           "3": ["policy_reader", "damage_assessor", "reserve_writer"],
           "6": ["policy_reader", "damage_assessor", "bi_sales", "bi_costs", "bi_mitigation", "reserve_writer"]}
OUT = ROOT / "data" / "out"
with (ROOT / "data" / "benchmark" / "truth.csv").open(encoding="utf-8") as f:
    TRUTH = {r["claim_id"]: r for r in csv.DictReader(f)}


def forced_plan(team):
    return {"steps": [{"specialist": s, "input": "Do your part of the assessment.", "expected_output": s, "reason": "benchmark",
                       "est_s": 0, "est_tokens": 0, "mark": "new"} for s in team], "total_s": 0, "total_tokens": 0}


async def main():
    async with AzureCliCredential() as credential:
        client = make_client(credential)
        specialists = build(client)
        judge = Agent(client=client, name="judge", default_options={"response_format": SCORE},
                      instructions="Score 0-100 against the rubric: policy section cited, deductible applied, BI basis stated when the "
                                   "plant stopped, reserve within 10% of the adjuster figure given. Return JSON {score, reasons[]}.")
        rows = []
        for claim, truth in TRUTH.items():
            for size, team in CONFIGS.items():
                started = time.monotonic()
                outputs, row = await run_plan(forced_plan(team), specialists, claim)
                verdict = json.loads((await judge.run(f"Adjuster figure: {truth['adjuster_final_eur']} EUR\n\n"
                                                      + "\n".join(outputs.values()))).text)
                rows.append({"claim": claim, "claim_type": truth["claim_type"], "agents": size, "quality": verdict["score"],
                             "seconds": round(time.monotonic() - started, 1), "tokens": row["tokens"]})
                print(f"{claim} x{size}: quality {verdict['score']}, {rows[-1]['seconds']} s, {row['tokens']} tokens")
        OUT.mkdir(parents=True, exist_ok=True)
        with (OUT / "granularity.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
        print("\nagents  quality  seconds  tokens")
        for size in CONFIGS:
            rs = [r for r in rows if r["agents"] == size]
            print(f"{size:>6}  {statistics.mean(r['quality'] for r in rs):7.1f}  {statistics.mean(r['seconds'] for r in rs):7.1f}  "
                  f"{statistics.mean(r['tokens'] for r in rs):6.0f}")


if __name__ == "__main__":
    asyncio.run(main())
