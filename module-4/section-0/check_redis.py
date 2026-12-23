"""Part 0: check Azure Managed Redis before Section 3 (one hash, one TTL, one message)."""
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
missing = [k for k in ("FOUNDRY_PROJECT_ENDPOINT", "COSMOS_ENDPOINT", "REDIS_HOST") if not filled(k)]
if missing:
    sys.exit("Fill in .env first: " + ", ".join(missing))

from redis import Redis
from redis_entraid.cred_provider import create_from_default_azure_credential

provider = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = Redis(host=os.environ["REDIS_HOST"], port=int(os.environ.get("REDIS_PORT", "10000")), ssl=True,
          credential_provider=provider, decode_responses=True)

print("PING      ", r.ping())
key = "setup-check:CLM-00000"
r.hset(key, mapping={"status": "open", "stage": "intake"})
r.expire(key, 60)
print("HGETALL   ", r.hgetall(key))
print("TTL       ", r.ttl(key), "s")

sub = r.pubsub()
sub.subscribe("setup-check")
sub.get_message(timeout=1)          # the subscribe confirmation
r.publish("setup-check", key)
msg = sub.get_message(timeout=3)
print("PUBSUB    ", msg["data"] if msg else "no message (check the data access policy)")
sub.close()
r.delete(key)
print("Redis is ready for Part 3.")
