"""Part 5: Monday morning. Read the latest checkpoint and continue where Friday stopped."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "section-4"))
from checkpoints import PLAN, assess, latest  # noqa: E402

base = latest()
if base is None:
    raise SystemExit("No checkpoint yet: run section-4/checkpoints.py first")
print(f"Monday: checkpoint {base['id']} from {base['updatedAt']}, step {base['step']} of {len(PLAN)} done")
if base["step"] >= len(PLAN):
    print("The assessment is complete; nothing to resume.")
else:
    assess(start=base, pause_s=0)
