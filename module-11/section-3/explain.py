"""Part 3: one claim's trace turned into three explanations, and a tamper-evident export.
Run: python section-3/explain.py data/traces/CLM-77519.jsonl"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import hashlib  # noqa: E402
import json  # noqa: E402

from common.util import jsonl, write  # noqa: E402


def findings(trace):
    return [s for s in trace if "finding" in s]


def decisions(trace):
    return [s for s in trace if "decision" in s]


def for_policyholder(trace):
    final = decisions(trace)[-1]
    held = any(d["decision"] == "HOLD" for d in decisions(trace))
    return (f"Your claim {trace[0]['claim']} was checked by our claims team. "
            + ("It was paused for a person to check an earlier roof repair. " if held else "")
            + f"Decision: {final['decision'].lower()}d on {final['at'][:10]} by a claims lead.")


def for_adjuster(trace):
    return [f"{s['agent']} {s['version']}: {s['finding']} (evidence {', '.join(s['evidence'])}, confidence {s.get('confidence', '-')})"
            for s in findings(trace)] + [f"{d.get('agent') or d['user']}: {d['decision']} because {d['reason']}" for d in decisions(trace)]


def for_auditor(trace):
    """Every span, hash-chained: changing any line breaks every hash after it."""
    chain, previous = [], "0" * 64
    for span in trace:
        body = json.dumps(span, sort_keys=True)
        digest = hashlib.sha256((previous + body).encode()).hexdigest()
        chain.append({**span, "prev": previous, "hash": digest})
        previous = digest
    return chain


def verify(chain):
    previous = "0" * 64
    for span in chain:
        body = json.dumps({k: v for k, v in span.items() if k not in ("prev", "hash")}, sort_keys=True)
        if span["prev"] != previous or hashlib.sha256((previous + body).encode()).hexdigest() != span["hash"]:
            return False
        previous = span["hash"]
    return True


if __name__ == "__main__":
    trace = jsonl(sys.argv[1] if len(sys.argv) > 1 else "data/traces/CLM-77519.jsonl")
    print("POLICYHOLDER\n  " + for_policyholder(trace))
    print("\nADJUSTER")
    for line in for_adjuster(trace):
        print("  - " + line)
    chain = for_auditor(trace)
    write(f"runs/{trace[0]['claim']}-audit.jsonl", "\n".join(json.dumps(s) for s in chain) + "\n")
    print(f"\nAUDITOR\n  runs/{trace[0]['claim']}-audit.jsonl: {len(chain)} spans, chain valid: {verify(chain)}")
    chain[3]["finding"] = "no flag"
    print(f"  after editing span 4: chain valid: {verify(chain)}")
