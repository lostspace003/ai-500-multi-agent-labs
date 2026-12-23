"""Part 6b: prompting or fine-tuning? Count what the prompt already covers; group what still fails by cause."""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import ROOT  # noqa: E402

REMEDY = {"terminology": "fine-tune candidate: 8,000 adjuster-reviewed examples, same gate",
          "wording_lookup": "retrieval over the policy wordings (Module 7)",
          "format": "one prompt clause", "escalation": "one prompt clause"}

with (ROOT / "data/scenarios.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
passed = [r for r in rows if r["prompt_pass"] == "1"]
failed = [r for r in rows if r["prompt_pass"] == "0"]
print(f"{len(rows)} claim scenarios: prompt engineering covers {len(passed)} ({len(passed) / len(rows):.0%})\n")
print(f"{'cause':16} {'n':>3}  remedy")
for cause, n in Counter(r["cause"] for r in failed).most_common():
    print(f"{cause:16} {n:3}  {REMEDY[cause]}")
candidates = [r for r in failed if r["cause"] == "terminology"]
print(f"\nfine-tuning is proposed for {len(candidates)} scenarios only ({len(candidates) / len(rows):.0%}), "
      "after the retrieval and prompt fixes, and it passes the same gate as a prompt")
