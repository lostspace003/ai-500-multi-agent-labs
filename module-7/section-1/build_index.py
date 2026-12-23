"""Part 1: one index over every source, the way Larkspur started: 1,000-character slices.
Run: python section-1/build_index.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import Counter  # noqa: E402

from common.documents import SOURCES, chunks  # noqa: E402
from common.search import build  # noqa: E402

ALL = "larkspur-all"

if __name__ == "__main__":
    everything = [c for source in SOURCES for c in chunks(source, "fixed")]
    for source, count in Counter(c["source"] for c in everything).items():
        print(f"  {source:13} {count:3} slices")
    first = next(c for c in everything if c["doc"] == "VM-2291")
    print("  first slice of VM-2291:", repr(first["content"][:120]), "...")
    build(ALL, everything)
