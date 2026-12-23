import csv
import json
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")  # USE_MODEL and the judge settings for Part 2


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


def load(rel):
    return yaml.safe_load(read(rel)) if rel.endswith((".yaml", ".yml")) else json.loads(read(rel))
