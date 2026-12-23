"""Part 0: show who DefaultAzureCredential signs in as; with USE_KEY_VAULT=1 wrap and unwrap one key."""
import base64
import json
import os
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
from azure.identity import DefaultAzureCredential

cred = DefaultAzureCredential()
try:
    token = cred.get_token("https://management.azure.com/.default").token
except Exception as e:
    sys.exit(f"No Entra ID sign-in found ({type(e).__name__}). Run: az login. Parts 1-4 and 6 still run locally.")
body = token.split(".")[1]
claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
print("Tenant    ", claims.get("tid"))
print("Object ID ", claims.get("oid"))
print("Signed in ", claims.get("upn") or claims.get("unique_name") or claims.get("appid"), f"({claims.get('idtyp', 'user')})")

if os.environ.get("USE_KEY_VAULT", "0") != "1":
    print("USE_KEY_VAULT=0: Part 5 uses local keys. Ready for Part 1.")
    sys.exit(0)

from azure.keyvault.keys import KeyClient
from azure.keyvault.keys.crypto import CryptographyClient, KeyWrapAlgorithm

keys = KeyClient(os.environ["KEY_VAULT_URL"], cred)
key = keys.create_rsa_key("ai500-setup-check", size=2048)
crypto = CryptographyClient(key, cred)
data_key = os.urandom(32)
wrapped = crypto.wrap_key(KeyWrapAlgorithm.rsa_oaep_256, data_key)
back = crypto.unwrap_key(KeyWrapAlgorithm.rsa_oaep_256, wrapped.encrypted_key)
print("Key Vault ", key.name, "wrap/unwrap", "OK" if back.key == data_key else "MISMATCH")
print("Ready for Part 1.")
