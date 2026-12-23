"""Part 6: what callers get during the transition: 410 Gone, or 200 with Deprecation and Sunset headers.
Run: python section-6/sunset.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from datetime import datetime, timezone  # noqa: E402

from common.util import jsonl  # noqa: E402

DEPRECATION = datetime(2026, 11, 1, tzinfo=timezone.utc)
SUNSET = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
SUCCESSOR = "https://api.larkspur-mutual.example/claims-assessor/v2/summaries"


def respond(request):
    at = datetime.fromisoformat(request["at"].replace("Z", "+00:00"))
    if not request.get("pinned_version") or at > SUNSET:
        return 410, {"Link": f'<{SUCCESSOR}>; rel="successor-version"'}
    return 200, {"Deprecation": f"@{int(DEPRECATION.timestamp())}", "Sunset": SUNSET.strftime("%a, %d %b %Y %H:%M:%S GMT"),
                 "Link": f'<{SUCCESSOR}>; rel="successor-version"'}


if __name__ == "__main__":
    for r in jsonl("data/sunset/requests.jsonl"):
        status, headers = respond(r)
        print(f"{r['at']}  {r['caller']:22} pin {str(r.get('pinned_version')):6} -> {status}  {headers}")
