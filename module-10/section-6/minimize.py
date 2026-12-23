"""Part 6: each agent receives only its fields; every hand-over writes an evidence record.
Run: python section-6/minimize.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402

import yaml  # noqa: E402

from common.util import ROOT, now, read  # noqa: E402

CONFIG = yaml.safe_load(read("fields.yaml"))
POLICY, CATEGORY = CONFIG["agents"], CONFIG["categories"]
EVIDENCE = ROOT / "runs" / "evidence.jsonl"


def mask(value):
    text = str(value).replace(" ", "")   # an IBAN is printed in groups: drop the spaces
    return "****" + text[-4:] if len(text) > 4 else "****"


def view(record, agent):
    rule = POLICY[agent]
    out = {f: record[f] for f in rule["fields"] if f in record}
    out |= {f: mask(record[f]) for f in rule.get("mask", []) if f in record}
    return out


def evidence(entry):
    EVIDENCE.parent.mkdir(exist_ok=True)
    with EVIDENCE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def hand_over(record, agent, context):
    seen = view(record, agent)
    evidence({"tenant": context["tenant"], "user": context["user"], "agent": agent, "claim": record["claim"],
              "purpose": POLICY[agent]["purpose"], "categories": sorted({CATEGORY[f] for f in seen}),
              "legal_basis": POLICY[agent]["legal_basis"], "retention": POLICY[agent]["retention"],
              "fields": len(seen), "at": now()})
    return seen


if __name__ == "__main__":
    record = json.loads(read("data/claims/CLM-77503.json"))
    unknown = sorted(set(record) - set(CATEGORY))
    print(f"{record['claim']}: {len(record)} fields; not classified (always dropped): {', '.join(unknown) or 'none'}")
    EVIDENCE.unlink(missing_ok=True)
    context = {"tenant": record["tenant"], "user": "t.nguyen"}
    for agent in POLICY:
        seen = hand_over(record, agent, context)
        health = sorted(f for f in seen if CATEGORY[f] == "health")
        print(f"\n{agent}: {len(seen)} fields{'   health: ' + ', '.join(health) if health else ''}")
        print("  ", ", ".join(f"{k}={v}" if str(v).startswith("****") else k for k, v in seen.items()))
    lines = [json.loads(l) for l in EVIDENCE.read_text(encoding="utf-8").splitlines()]
    print(f"\nruns/evidence.jsonl: {len(lines)} records; health data processed by: "
          + ", ".join(e["agent"] for e in lines if "health" in e["categories"]))
