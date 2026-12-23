"""Reference data behind the tools, in the formats the source systems export:
policy wordings as PDF (the wording store), quotes as JSON (the repair network's API), policyholders as CSV (the policy admin system)."""
import csv
import json
import re
from datetime import datetime, timezone

from pypdf import PdfReader

from .clients import ROOT, read

VERSION = "1.1.0"
CLAUSE = re.compile(r"^Clause (\d+\.\d+)$")
FOOTER = re.compile(r"^Larkspur Mutual · .+ · page \d+ of \d+$")


def wording_from_pdf(path):
    """{effective_from, clauses} parsed from a wording PDF: one 'Clause n.n' heading per clause."""
    lines = [l.strip() for page in PdfReader(path).pages for l in (page.extract_text() or "").splitlines()]
    wording, current = {"effective_from": None, "clauses": {}}, None
    for line in lines:
        if not line or FOOTER.match(line):
            continue
        if line.startswith("Effective from "):
            wording["effective_from"] = line.removeprefix("Effective from ")
        elif (head := CLAUSE.match(line)):
            current = head.group(1)
            wording["clauses"][current] = ""
        elif current:
            wording["clauses"][current] = (wording["clauses"][current] + " " + line).strip()
    return wording


WORDINGS = {p.stem: wording_from_pdf(p) for p in sorted((ROOT / "data" / "wordings").glob("*.pdf"))}
QUOTES = json.loads(read("data/quotes.json"))              # claim -> [quotes]
with (ROOT / "data" / "policyholders.csv").open(encoding="utf-8") as f:
    POLICYHOLDERS = {row.pop("policy"): row for row in csv.DictReader(f)}


def now():
    return datetime.now(timezone.utc)


def quotes_latest(claim):
    items = sorted(QUOTES[claim], key=lambda q: q["issued_at"])
    return items[-1]


def book(claim, date):
    return {"claim": claim, "date": date, "reference": f"INS-{claim[-5:]}-{date.replace('-', '')}",
            "source": "inspection-calendar"}
