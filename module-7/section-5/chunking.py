"""Part 5: what fixed slices and page breaks do to clauses, and the same clause cut by structure. Runs locally.
Run: python section-5/chunking.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import re  # noqa: E402
from collections import Counter  # noqa: E402

from pypdf import PdfReader  # noqa: E402

from common.documents import FOOTER, HEADING, SECTION, fixed, load, structure  # noqa: E402


def cut_by_slices(doc, source, raw):
    counts = Counter(cid for c in fixed(doc, source, raw) for cid in c["clauses"])
    return sorted(cid for cid, n in counts.items() if n > 1)


def cut_by_pages(doc, source, path):
    pattern, split, last = re.compile(HEADING[source]), [], None
    for page in PdfReader(path).pages:
        lines = [l.strip() for l in (page.extract_text() or "").splitlines() if l.strip() and not FOOTER.match(l.strip())]
        if last and lines and not pattern.match(lines[0]) and not SECTION.match(lines[0]):
            split.append(last)                               # the page starts in the middle of a clause
        for line in lines:
            head = pattern.match(line)
            if head:
                last = f"{doc}:{head.group(1)}"
    return split


if __name__ == "__main__":
    for source in ("wordings", "endorsements"):
        for d in load(source):
            slices, pages = cut_by_slices(d["doc"], source, d["raw"]), cut_by_pages(d["doc"], source, d["path"])
            total = len(structure(d["doc"], source, d["raw"]))
            print(f"{d['doc']:8} {total:2} clauses · cut by 1,000-char slices: {len(slices):2} · cut by page breaks: {len(pages)}")
    vm = next(d for d in load("wordings") if d["doc"] == "VM-2291")
    print("\nVM-2291 clause 4.2, as fixed slices:")
    for c in fixed("VM-2291", "wordings", vm["raw"]):
        if "VM-2291:4.2" in c["clauses"]:
            print(f"  [{c['id']}] ...{c['content'][-160:]!r}" if c["clauses"][0] != "VM-2291:4.2" else f"  [{c['id']}] {c['content'][:160]!r}...")
    print("\nVM-2291 clause 4.2 and 4.3, by structure:")
    for c in structure("VM-2291", "wordings", vm["raw"]):
        if c["id"] in ("VM-2291:4.2", "VM-2291:4.3"):
            print(f"  [{c['id']}] {c['title']}\n    {c['content'].strip()[:200]}")
