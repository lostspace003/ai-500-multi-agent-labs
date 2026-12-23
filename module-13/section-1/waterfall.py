"""Part 1: one claim's spans as a waterfall; orphan spans show where the trace context was lost.
Run: python section-1/waterfall.py data/spans/CLM-77531.jsonl"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402

from common.util import jsonl  # noqa: E402


def tree(spans, trace_id):
    children = defaultdict(list)
    for s in spans:
        if s["trace_id"] == trace_id:
            children[s["parent_id"]].append(s)
    for kids in children.values():
        kids.sort(key=lambda s: s["start"])
    return children


def show(children, parent=None, depth=0, t0=None):
    for s in children.get(parent, []):
        t0 = t0 or s["start"]
        flag = "  ERROR" if s["status"] == "ERROR" else ""
        print(f"{'  ' * depth}{s['name']:<44} {s['agent']:22} {s['duration_ms'] / 1000:>8.1f} s{flag}")
        show(children, s["span_id"], depth + 1, t0)


def orphans(spans, trace_id):
    """Spans from the same moment and claim that started a trace of their own: propagation was lost."""
    return [s for s in spans if s["trace_id"] != trace_id and s["parent_id"] is None]


if __name__ == "__main__":
    spans = jsonl(sys.argv[1] if len(sys.argv) > 1 else "data/spans/CLM-77531.jsonl")
    root = next(s for s in spans if s["parent_id"] is None and s["attributes"].get("claim.id"))
    children = tree(spans, root["trace_id"])
    count = sum(len(v) for v in children.values())
    print(f"trace {root['trace_id']} · {root['attributes']['claim.id']} · {count} spans · {root['duration_ms'] / 60000:.1f} min\n")
    show(children)
    lost = orphans(spans, root["trace_id"])
    print(f"\n{len(lost)} orphan spans from {sorted({s['agent'] for s in lost})}: "
          f"{sorted({s['name'] for s in lost})}, each {lost[0]['duration_ms'] / 1000:.1f} s, status {lost[0]['attributes'].get('http.status_code')}")
    print("-> the fraud specialist's tool client did not inject traceparent into the MCP call")
