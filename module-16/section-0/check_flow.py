"""Part 0: read the approval flow's trigger schema; with APPLY=1 post one test request."""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def filled(name):
    v = os.environ.get(name, "")
    return v if v and "<" not in v else ""


load_env()
flow = json.loads((ROOT / "flows" / "approval-flow.json").read_text(encoding="utf-8"))
schema = flow["definition"]["triggers"]["manual"]["inputs"]["schema"]["properties"]
print("Trigger fields:", ", ".join(f"{k} ({v['type']})" for k, v in schema.items()))

payload = {k: ({} if v["type"] == "object" else "setup-check") for k, v in schema.items()}
payload.update(approval_id="SETUP-0000",
               due=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(timespec="seconds"))
print(json.dumps(payload, indent=2))

url = filled("FLOW_URL")
if os.environ.get("APPLY", "0") != "1" or not url:
    sys.exit("APPLY=0 or no FLOW_URL: nothing posted. Ready for Part 1.")

import requests

r = requests.post(url, json=payload, timeout=30)
print("Flow answered", r.status_code, "(202 means the run started)")
print(f"Reject the test card in the '{os.environ.get('TEAMS_CHANNEL', 'Claims approvals')}' channel.")
