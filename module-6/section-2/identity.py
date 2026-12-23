"""Part 2: identity passthrough. Validate the adjuster's token, exchange it on-behalf-of, apply the broker rule.
Run: python section-2/identity.py  (signs three local test tokens; with ENTRA_TENANT_ID set, the same code validates real Entra tokens)."""
import json
import sys
import time
from pathlib import Path

import jwt
from azure.identity import ManagedIdentityCredential, OnBehalfOfCredential

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import env  # noqa: E402
from common.data import POLICYHOLDERS  # noqa: E402

TENANT, APP_ID, UAMI = env("ENTRA_TENANT_ID"), env("MCP_APP_ID", "larkspur-claims-tools"), env("MCP_IDENTITY_CLIENT_ID")
AUTHORITY = f"https://login.microsoftonline.com/{TENANT}" if TENANT else None
ISSUER = f"{AUTHORITY}/v2.0" if TENANT else "local-test"
AUDIENCE = APP_ID if TENANT else f"api://{APP_ID}"   # a v2.0 token carries the client ID
JWKS = jwt.PyJWKClient(f"{AUTHORITY}/discovery/v2.0/keys") if TENANT else None
LOCAL_KEY = "local-only-not-a-secret-32-bytes-min"  # local mode only; real tokens are RS256 from Entra


def caller(headers):
    """1 · validate the incoming token: signature, issuer, audience, expiry, scope. Returns (token, claims)."""
    token = headers["authorization"].removeprefix("Bearer ")
    key, algorithms = (JWKS.get_signing_key_from_jwt(token).key, ["RS256"]) if JWKS else (LOCAL_KEY, ["HS256"])
    claims = jwt.decode(token, key, algorithms=algorithms, audience=AUDIENCE, issuer=ISSUER)
    if "claims.read" not in claims.get("scp", "").split():
        raise PermissionError("scope claims.read missing")
    return token, claims                          # oid, name, broker


def downstream(user_token):
    """2 · on-behalf-of, keyless: the app trusts the identity (federated credential); its token is the client assertion."""
    if not TENANT:
        return None                               # local mode: no exchange
    assertion = lambda: ManagedIdentityCredential(client_id=UAMI).get_token("api://AzureADTokenExchange/.default").token  # noqa: E731
    return OnBehalfOfCredential(tenant_id=TENANT, client_id=APP_ID, client_assertion_func=assertion, user_assertion=user_token)


def store_get(policy, credential):
    """Stand-in for the policyholder store: a Cosmos container read with the on-behalf-of credential in production."""
    return dict(POLICYHOLDERS[policy])


def mask(record):
    return {**record, "iban": "[IBAN]"}


def audit(claims, tool, outcome):
    print("   audit:", json.dumps({"oid": claims.get("oid"), "name": claims.get("name"), "broker": claims.get("broker"),
                                   "tool": tool, "outcome": outcome, "at": int(time.time())}))


def lookup_policyholder(policy, headers):
    """The tool body from server.py, with identity: validate, exchange, apply the broker rule, mask."""
    token, claims = caller(headers)
    record = store_get(policy, credential=downstream(token))
    if record["broker"] != claims.get("broker"):   # 3 · the broker's book
        audit(claims, "lookup_policyholder", "denied")
        raise PermissionError(f"policy {policy} is outside the caller's book ({claims.get('broker')})")
    audit(claims, "lookup_policyholder", "ok")
    return mask(record)


def local_token(name, broker, scope="claims.read"):
    return jwt.encode({"iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 600, "oid": f"oid-{name.split()[0].lower()}",
                       "name": name, "broker": broker, "scp": scope}, LOCAL_KEY, algorithm="HS256")


if __name__ == "__main__":
    if TENANT:
        sys.exit("Local demo: leave ENTRA_TENANT_ID unset. With it set, caller() validates real Entra tokens with the same code.")
    callers = [("Hansa adjuster, Hansa policy", local_token("Anke Weber", "hansa"), "VM-2291"),
               ("Hansa adjuster, Nordwest policy", local_token("Anke Weber", "hansa"), "NW-5510"),
               ("token without the scope", local_token("Build Agent", "hansa", scope="openid"), "VM-2291")]
    for label, token, policy in callers:
        print(f"\n{label} -> {policy}")
        try:
            print("   record:", lookup_policyholder(policy, {"authorization": f"Bearer {token}"}))
        except PermissionError as error:
            print("   DENIED:", error)
