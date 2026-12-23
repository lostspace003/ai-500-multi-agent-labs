"""Four sources, four formats: wordings and endorsements as PDF, repair guides as Markdown, claim notes as text.
Two chunkers: fixed slices (the baseline) and structure (clauses, steps, dated entries)."""
import re

from pypdf import PdfReader

from .clients import ROOT

SOURCES = {"wordings": ("data/wordings", "*.pdf"), "endorsements": ("data/endorsements", "*.pdf"),
           "guides": ("data/repair-guides", "*.md"), "notes": ("data/notes", "*.txt")}
HEADING = {"wordings": r"^(\d+\.\d+) (.+)$",
           "endorsements": r"^Clause (\d+) - (.+)$",
           "guides": r"^## (\d+) (.+)$",
           "notes": r"^(\d{4}-\d{2}-\d{2}) (.+)$"}
SECTION = re.compile(r"^\d+ [A-Z]")                       # "4 Basis of settlement" in a wording
FOOTER = re.compile(r"^Larkspur Mutual · .+ · page \d+ of \d+$")


def pdf_text(path, strip=True):
    pages = [page.extract_text() or "" for page in PdfReader(path).pages]
    lines = [line.strip() for page in pages for line in page.splitlines()]
    return "\n".join(line for line in lines if line and not (strip and FOOTER.match(line)))


def load(source):
    """[{doc, source, path, raw}] where raw is the text as extracted, footers included."""
    folder, pattern = SOURCES[source]
    docs = []
    for path in sorted((ROOT / folder).glob(pattern)):
        raw = pdf_text(path, strip=False) if path.suffix == ".pdf" else path.read_text(encoding="utf-8")
        docs.append({"doc": path.stem, "source": source, "path": path, "raw": raw})
    return docs


def spans(doc, source, text):
    """(clause id, start, end) for every heading in the text: what each character belongs to."""
    marks = [(m.start(), f"{doc}:{m.group(1)}") for m in re.finditer(HEADING[source], text, re.M)]
    return [(cid, start, marks[i + 1][0] if i + 1 < len(marks) else len(text)) for i, (start, cid) in enumerate(marks)]


def fixed(doc, source, text, size=1000):
    """The baseline: 1,000-character slices, footers and all. clauses = every clause the slice touches."""
    marks = spans(doc, source, text)
    out = []
    for n, start in enumerate(range(0, len(text), size)):
        end = start + size
        out.append({"id": f"{doc}-c{n:02d}", "doc": doc, "source": source, "title": doc, "content": text[start:end],
                    "clauses": [cid for cid, s, e in marks if s < end and e > start]})
    return out


def split_long(chunk, limit=2000):
    if len(chunk["content"]) <= limit:
        return [chunk]
    sentences, parts, current = re.split(r"(?<=[.!?])\s+", chunk["content"]), [], ""
    for sentence in sentences:
        if current and len(current) + len(sentence) > limit:
            parts.append(current)
            current = ""
        current += sentence + " "
    parts.append(current)
    return [{**chunk, "id": f"{chunk['id']}-p{i + 1}", "content": part.strip()} for i, part in enumerate(parts)]


def structure(doc, source, text, limit=2000):
    """One chunk per clause, step or dated entry; the heading path travels with it; footers removed first."""
    pattern, chunks, section = re.compile(HEADING[source]), [], ""
    for line in text.splitlines():
        if FOOTER.match(line.strip()):
            continue
        head = pattern.match(line)
        if head:
            clause = f"{doc}:{head.group(1)}"
            chunks.append({"id": clause, "doc": doc, "source": source, "clauses": [clause], "content": "",
                           "title": f"{section} › {line.lstrip('# ')}".strip(" ›")})
        elif source == "wordings" and SECTION.match(line):
            section = line                                  # "4 Basis of settlement"
        elif chunks:
            chunks[-1]["content"] += line + "\n"
    return [part for c in chunks for part in split_long(c, limit)]


def chunks(source, chunker="fixed"):
    cut = fixed if chunker == "fixed" else structure
    return [c for d in load(source) for c in cut(d["doc"], source, d["raw"])]
