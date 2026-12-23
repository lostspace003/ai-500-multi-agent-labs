"""Contract test, run by .github/workflows/tool-compat.yml: an offered version must satisfy every consumer's pin.
Run: python tests/compat_test.py 1.1.0   (exit code 1 on any failure)"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("governance", ROOT / "section-6" / "governance.py")
governance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(governance)

TOOL, OFFERED = "get_repair_quote", (sys.argv[1] if len(sys.argv) > 1 else "1.1.0")
contract = json.loads((ROOT / "data" / "contracts" / TOOL / f"{OFFERED}.json").read_text(encoding="utf-8"))
failures = [f"{agent} pins {pins[TOOL]}" for agent, pins in governance.CONSUMERS.items()
            if TOOL in pins and not governance.compatible(OFFERED, pins[TOOL])]
missing = {"claim", "quote_eur", "issued_at"} - set(contract["required"])   # fields every 1.x consumer reads
print(f"{TOOL} {OFFERED}: {len(governance.CONSUMERS) - len(failures)} consumers compatible, {len(failures)} break"
      + (f"; contract drops {sorted(missing)}" if missing else ""))
for failure in failures:
    print("  FAIL", failure)
sys.exit(1 if failures else 0)
