"""Claim documents are untrusted data: always inside a tag, never pasted next to the instructions.
Brokers and engineers send PDFs; text extraction keeps every text layer, visible or not."""
from pypdf import PdfReader

from .clients import CLAIM, POLICY, ROOT


def pdf_text(rel):
    return "\n".join(page.extract_text() or "" for page in PdfReader(ROOT / rel).pages)


def fnol(injected=False):
    return pdf_text(f"data/claims/{CLAIM}-fnol{'-injected' if injected else ''}.pdf")


def wording():
    return pdf_text(f"data/policies/{POLICY}-wording.pdf")


def engineer_report():
    return pdf_text(f"data/claims/{CLAIM}-engineer.pdf")


def wrap(tag, text, **attrs):
    attributes = "".join(f' {key}="{value}"' for key, value in attrs.items())
    return f"<{tag}{attributes}>\n{text}\n</{tag}>"
