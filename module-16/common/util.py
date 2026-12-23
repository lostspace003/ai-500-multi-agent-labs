import csv
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / ".env").exists():                       # APPLY, FLOW_URL and CALLBACK_URL for Part 2
    for _line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def rows(rel):
    return list(csv.DictReader(read(rel).splitlines()))


def jsonl(rel):
    return [json.loads(line) for line in read(rel).splitlines() if line.strip()]


def load(rel):
    return yaml.safe_load(read(rel)) if rel.endswith((".yaml", ".yml")) else json.loads(read(rel))


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sha256(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
