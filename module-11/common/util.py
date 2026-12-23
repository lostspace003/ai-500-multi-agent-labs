import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
for line in ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []:   # USE_LANGUAGE=1 in .env: Part 4
    if "=" in line and not line.lstrip().startswith("#"):
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def rows(rel):
    return list(csv.DictReader(read(rel).splitlines()))


def jsonl(rel):
    return [json.loads(line) for line in read(rel).splitlines() if line.strip()]
