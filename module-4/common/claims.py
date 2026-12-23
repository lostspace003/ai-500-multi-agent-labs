"""Evidence readers over the data folder (plain functions; the Agent Framework tools wrap them)."""
import csv
import json
from email import policy as email_policy
from email.parser import BytesParser
from pathlib import Path

from pypdf import PdfReader

DATA = Path(__file__).resolve().parents[1] / "data"


def text_of(path):
    """A claim file as the model reads it: PDF (brokers, adjusters, wordings), email, or plain text and JSON."""
    if path.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if path.suffix == ".eml":
        mail = BytesParser(policy=email_policy.default).parse(path.open("rb"))
        body = mail.get_body(("plain",)).get_content()
        return f"From: {mail['from']}\nDate: {mail['date']}\nSubject: {mail['subject']}\n\n{body}"
    return path.read_text(encoding="utf-8")


def _read(folder, stem):
    """The file data/<folder>/<stem>.<any extension>: the format is whatever the sender used."""
    for path in sorted((DATA / folder).glob(f"{stem}.*")):
        return text_of(path)
    return f"Not found: {folder}/{stem}"


def get_policy(policy_id: str) -> str:
    return _read("policies", policy_id)


def get_adjuster_report(claim_id: str) -> str:
    return _read("adjuster", f"{claim_id}-site-report")


def _csv(path):
    if not path.exists():
        return f"Not found: {path.name}"
    with path.open(encoding="utf-8") as f:
        return json.dumps(list(csv.DictReader(f)))


def get_repair_quotes(claim_id: str) -> str:
    return _csv(DATA / "quotes" / f"{claim_id}-quotes.csv")


def get_business_interruption(claim_id: str) -> str:
    return _csv(DATA / "bi" / f"{claim_id}-business-interruption.csv")


def get_fnol(claim_id: str) -> str:
    return _read("claims", f"{claim_id}-fnol")


def weather(claim_id: str) -> str:
    return _read("sources", "weather-2026-10-02")


def fire_brigade(claim_id: str) -> str:
    return _read("sources", "fire-brigade-report")


def sensors(claim_id: str) -> str:
    return _read("sources", "sensors-line2")


def storm_batch():
    with (DATA / "storm" / "claims-batch.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))
