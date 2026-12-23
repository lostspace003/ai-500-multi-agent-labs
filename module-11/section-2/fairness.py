"""Part 2: equalized odds on the fraud flag (false-positive gap, true positives kept), and the gate a change must pass.
Run: python section-2/fairness.py data/decisions-2026-09.csv data/decisions-2026-10.csv"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.util import rows  # noqa: E402

PARITY_FLOOR, FPR_GAP_MAX = 0.8, 0.03


def by_segment(data):
    out = {}
    for r in data:
        out.setdefault("wilhelmsburg" if r["district"] == "wilhelmsburg" else "other", []).append(r)
    return out


def metrics(data):
    seg = by_segment(data)
    rate = lambda rs, f: sum(f(r) for r in rs) / max(len(rs), 1)  # noqa: E731
    m = {}
    for g, rs in seg.items():
        clean = [r for r in rs if r["confirmed_fraud"] == "0"]
        fraud = [r for r in rs if r["confirmed_fraud"] == "1"]
        m[g] = {"flag_rate": rate(rs, lambda r: r["fraud_flag"] == "1"),
                "fpr": rate(clean, lambda r: r["fraud_flag"] == "1"),
                "tpr": rate(fraud, lambda r: r["fraud_flag"] == "1")}
    flags = [v["flag_rate"] for v in m.values()]
    m["parity"] = min(flags) / max(flags)
    m["fpr_gap"] = abs(m["wilhelmsburg"]["fpr"] - m["other"]["fpr"])
    return m


def gate(m):
    failed = []
    if m["parity"] < PARITY_FLOOR:
        failed.append(f"parity {m['parity']:.2f} < {PARITY_FLOOR}")
    if m["fpr_gap"] > FPR_GAP_MAX:
        failed.append(f"false-positive gap {m['fpr_gap']:.3f} > {FPR_GAP_MAX}")
    return failed


if __name__ == "__main__":
    for path in sys.argv[1:] or ["data/decisions-2026-09.csv", "data/decisions-2026-10.csv"]:
        m = metrics(rows(path))
        print(f"{path}")
        for g in ("wilhelmsburg", "other"):
            print(f"  {g:13} flagged {m[g]['flag_rate']:.1%}  false positives {m[g]['fpr']:.1%}  caught fraud {m[g]['tpr']:.0%}")
        failed = gate(m)
        print(f"  parity {m['parity']:.2f}  fpr gap {m['fpr_gap']:.3f}  ->  {'FAIL: ' + '; '.join(failed) if failed else 'PASS'}\n")
