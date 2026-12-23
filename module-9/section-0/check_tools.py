"""Part 0: check git, the GitHub CLI and the Azure CLI; with APPLY=1 also check sign-in."""
import os
import shutil
import subprocess
import sys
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
apply = os.environ.get("APPLY", "0") == "1"
for tool, need in (("git", True), ("gh", apply), ("az", apply)):
    path = shutil.which(tool)
    print(f"{'OK  ' if path else ('FAIL' if need else 'INFO')}  {tool:4} {path or 'not found (needed only with APPLY=1)'}")

manifests = sorted((ROOT / "agents").glob("*/agent.yaml"))
print(f"OK    {len(manifests)} agent manifests in agents/")

if not apply:
    print("APPLY=0: the lab prints the gh and az commands instead of running them. Ready for Part 1.")
    sys.exit(0)


def run(*cmd):
    p = subprocess.run([shutil.which(cmd[0]), *cmd[1:]], capture_output=True, text=True)
    return p.returncode == 0, (p.stdout or p.stderr).strip().splitlines()[:1]


repo = os.environ.get("GITHUB_REPOSITORY", "")
for label, cmd in (("gh signed in", ("gh", "auth", "status")),
                   ("repository", ("gh", "repo", "view", repo, "--json", "nameWithOwner", "-q", ".nameWithOwner")),
                   ("az signed in", ("az", "account", "show", "--query", "name", "-o", "tsv"))):
    ok, out = run(*cmd)
    print(f"{'OK  ' if ok else 'FAIL'}  {label:14} {' '.join(out)}")
print("Ready for Part 1.")
