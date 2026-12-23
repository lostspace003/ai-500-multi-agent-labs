"""Part 1: replay a failed trace from its snapshots, with the recorded tool responses as mocks.
Run: python section-1/replay.py CLM-81207 [--version 2.6.0]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

from common.util import load  # noqa: E402

PROMPTS = load("data/prompts/damage-specialist.json")
API_FORMAT = re.compile(r"^\d+\.\d{2}$")          # the payment API's rule (data/payment-api-spec.pdf)


def damage_specialist(snapshot, version):
    """Deterministic stand-in for the agent: same inputs and mocked tools, rule from the prompt version."""
    quote = snapshot["tool_responses"][0]["response"]["total"]
    amount = quote - 500
    if "German style" in PROMPTS[version]["amount_rule"] and snapshot.get("tenant") == "nordwest":
        return f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{amount:.2f}"


def load_snapshots(claim):
    """From Blob Storage when SNAPSHOT_ACCOUNT is set (keyless, one blob per claim), otherwise from data/snapshots."""
    account = os.environ.get("SNAPSHOT_ACCOUNT", "")
    if not account:
        return load(f"data/snapshots/{claim}.json")
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobClient
    blob = BlobClient(f"https://{account}.blob.core.windows.net", os.environ.get("SNAPSHOT_CONTAINER", "replay-snapshots"),
                      f"{claim}.json", credential=DefaultAzureCredential())
    return json.loads(blob.download_blob().readall())


def replay(snapshots, version):
    for s in snapshots:
        if s["agent"] == "damage-specialist":
            amount = damage_specialist(s, version)
            ok = bool(API_FORMAT.match(amount))
            return amount, ok, PROMPTS[version]["prompt_hash"]


if __name__ == "__main__":
    claim = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "CLM-81207"
    snapshots = load_snapshots(claim)
    print(f"{claim}: {len(snapshots)} snapshots, trace {snapshots[0]['trace_id']}")
    for s in snapshots:
        print(f"  {s['step']} {s['agent']:20} {s['agent_version']:6} {s['model_deployment']} {s['model_version']}  "
              f"prompt {s['prompt_hash']}  -> {s['output']}")
    for version in ("2.6.1", "2.6.0"):
        amount, ok, ph = replay(snapshots, version)
        print(f"replay damage-specialist {version} ({ph}): amount {amount!r} -> payment API {'accepts' if ok else 'rejects'}")
    same = {k for k in ("model_deployment", "model_version") if len({s[k] for s in snapshots}) == 1}
    print("unchanged between runs: model", ", ".join(sorted(same)), "| changed: prompt hash of damage-specialist")
