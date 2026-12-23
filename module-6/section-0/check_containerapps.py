"""Part 0: check the Azure CLI, the Container Apps extension, the registry and the environment."""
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
AZ = shutil.which("az")
if not AZ:
    sys.exit("Install the Azure CLI first: https://aka.ms/installazurecli")


def az(*args):
    p = subprocess.run([AZ, *args, "-o", "tsv"], capture_output=True, text=True)
    return p.returncode == 0, (p.stdout or p.stderr).strip().splitlines()[0] if (p.stdout or p.stderr).strip() else ""


rg, acr, env = os.environ.get("AZURE_RESOURCE_GROUP", ""), filled("ACR_NAME"), os.environ.get("CONTAINERAPPS_ENV", "")
checks = [
    ("Signed in", ("account", "show", "--query", "name"), "az login"),
    ("containerapp extension", ("extension", "show", "--name", "containerapp", "--query", "version"),
     "az extension add --name containerapp --upgrade"),
    ("Container Registry", ("acr", "show", "-n", acr or "missing", "--query", "loginServer"),
     f"az acr create -g {rg} -n <name> --sku Basic, then set ACR_NAME"),
    ("Container Apps environment", ("containerapp", "env", "show", "-n", env, "-g", rg, "--query", "properties.provisioningState"),
     f"az containerapp env create -n {env} -g {rg} -l {os.environ.get('AZURE_LOCATION', 'swedencentral')}"),
]
failed = 0
for label, args, fix in checks:
    ok, out = az(*args)
    print(f"{'OK  ' if ok else 'FAIL'}  {label:28} {out if ok else 'fix: ' + fix}")
    failed += not ok
print(f"{'OK  ' if shutil.which('docker') else 'INFO'}  {'Docker':28} {'found' if shutil.which('docker') else 'not found; az acr build works without it'}")
sys.exit("Fix the lines marked FAIL, then run again." if failed else "Ready for Part 1.")
