"""Part 4: personal data and health data detected and redacted before a document moves to the next agent.
Run: python section-4/redact.py        (USE_LANGUAGE=1 adds Azure AI Language PII detection)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import os  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from email import policy as email_policy  # noqa: E402
from email.parser import BytesParser  # noqa: E402

from pypdf import PdfReader  # noqa: E402

from common.util import ROOT, write  # noqa: E402

PATTERNS = {
    "IBAN": r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b",
    "PHONE": r"\+\d{2}(?:[\s-]?\d{2,4}){2,4}",
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "DOB": r"\b(?:born|date of birth)\s+\d{2}\.\d{2}\.\d{4}|\(date of birth \d{2}\.\d{2}\.\d{4}",
    "INSURANCE_NO": r"\b[A-Z]\d{9}\b",
    "HEALTH": r"(?i)\b(?:whiplash|diagnosis[^.\n]*|distortion of the cervical spine[^.\n]*|neck pain|physiotherapy[^.\n]*|HWS-Distorsion|unfit for work[^.\n]*|sick leave)",
}
KEEP = r"\b(?:CLM|REC|MT|VM|NW)-[\w-]+\b"          # claim, recovery and policy numbers stay: the next agent needs them


def text_of(path):
    if path.suffix == ".pdf":
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    if path.suffix == ".eml":
        mail = BytesParser(policy=email_policy.default).parse(path.open("rb"))
        return f"From: {mail['from']}\nSubject: {mail['subject']}\n\n{mail.get_body(('plain',)).get_content()}"
    return path.read_text(encoding="utf-8")


def language_entities(text):
    """Azure AI Language PII detection, keyless; returns (category, text) pairs."""
    from azure.ai.textanalytics import TextAnalyticsClient
    from azure.identity import DefaultAzureCredential
    client = TextAnalyticsClient(os.environ["LANGUAGE_ENDPOINT"], DefaultAzureCredential())
    result = client.recognize_pii_entities([text[:5000]], language="en", categories_filter=["Person", "Address"])[0]
    return [(e.category.upper(), e.text) for e in result.entities if not re.fullmatch(KEEP, e.text)]


def redact(text):
    found = Counter()
    for label, pattern in PATTERNS.items():
        text, n = re.subn(pattern, f"[{label}]", text)
        found[label] += n
    if os.environ.get("USE_LANGUAGE") == "1":
        for label, value in language_entities(text):
            if value in text and not value.startswith("["):
                text = text.replace(value, f"[{label}]")
                found[label] += 1
    return text, found


if __name__ == "__main__":
    total = Counter()
    for path in sorted((ROOT / "data" / "docs").iterdir()):
        clean, found = redact(text_of(path))
        total += found
        write(f"runs/redacted/{path.stem}.txt", clean)
        print(f"{path.name:32} {path.suffix:5} " + ", ".join(f"{k} {v}" for k, v in found.items() if v))
        kept = sorted(set(re.findall(KEEP, clean)))
        print(f"   kept for the next agent: {', '.join(kept) or '-'}")
    print("\ntotal:", dict(total))
