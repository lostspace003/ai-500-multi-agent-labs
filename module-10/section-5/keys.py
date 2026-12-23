"""Part 5: envelope encryption with a key per broker; revoke the key and the broker's records are unreadable.
Run: python section-5/keys.py seal | revoke nordwest | read      (USE_KEY_VAULT=1 for Key Vault keys)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import base64  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402

from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402
from cryptography.hazmat.primitives.keywrap import aes_key_unwrap, aes_key_wrap  # noqa: E402

from common.util import ROOT, read, write  # noqa: E402

SENSITIVE = ["iban", "injuries", "notes"]
STATE = ROOT / "runs" / "keys.json"


def b64(data):
    return base64.b64encode(data).decode()


def unb64(text):
    return base64.b64decode(text)


class LocalKeys:
    """One AES key-wrap key per broker in runs/keys.json, standing in for the broker's Key Vault key."""

    def __init__(self):
        self.state = json.loads(STATE.read_text()) if STATE.exists() else {}

    def _save(self):
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(self.state, indent=1))

    def current(self, broker):
        if broker not in self.state:
            self.state[broker] = {"version": "v1", "key": b64(os.urandom(32)), "enabled": True}
            self._save()
        return f"kek-{broker}/{self.state[broker]['version']}"

    def disabled(self, broker):
        return not self.state.get(broker, {}).get("enabled", False)

    def revoke(self, broker):
        self.state[broker]["enabled"] = False
        self._save()

    def wrap(self, broker, data_key):
        self.current(broker)
        return aes_key_wrap(unb64(self.state[broker]["key"]), data_key)

    def unwrap(self, broker, wrapped, key_id):
        return aes_key_unwrap(unb64(self.state[broker]["key"]), wrapped)   # one local version per broker


class VaultKeys(LocalKeys):
    """The same calls against Key Vault: RSA key kek-<broker>, wrapKey/unwrapKey (RSA-OAEP-256) with the agent's identity."""

    def __init__(self):
        from azure.identity import DefaultAzureCredential
        from azure.keyvault.keys import KeyClient
        self.credential = DefaultAzureCredential()
        self.keys = KeyClient(os.environ["KEY_VAULT_URL"], self.credential)

    def _crypto(self, key_id):
        from azure.keyvault.keys.crypto import CryptographyClient
        return CryptographyClient(key_id, self.credential)

    def current(self, broker):
        return self.keys.get_key(f"kek-{broker}").id   # the latest version; stored with each record

    def disabled(self, broker):
        return not any(p.enabled for p in self.keys.list_properties_of_key_versions(f"kek-{broker}"))

    def revoke(self, broker):
        for p in self.keys.list_properties_of_key_versions(f"kek-{broker}"):   # every version, not only the latest
            self.keys.update_key_properties(p.name, p.version, enabled=False)

    def wrap(self, broker, data_key):
        from azure.keyvault.keys.crypto import KeyWrapAlgorithm
        return self._crypto(self.current(broker)).wrap_key(KeyWrapAlgorithm.rsa_oaep_256, data_key).encrypted_key

    def unwrap(self, broker, wrapped, key_id):
        from azure.core.exceptions import HttpResponseError
        from azure.keyvault.keys.crypto import KeyWrapAlgorithm
        try:   # the key version recorded with the record
            return self._crypto(key_id).unwrap_key(KeyWrapAlgorithm.rsa_oaep_256, wrapped).key
        except HttpResponseError as error:   # a disabled version refuses unwrapKey
            raise PermissionError(f"key for {broker} is revoked") from error


KEYS = VaultKeys() if os.environ.get("USE_KEY_VAULT") == "1" else LocalKeys()


def seal(record, broker):
    data_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    fields = {f: record.pop(f) for f in SENSITIVE}
    cipher = AESGCM(data_key).encrypt(nonce, json.dumps(fields).encode(), None)
    return {**record, "broker": broker, "sealed": b64(nonce + cipher),
            "wrapped_key": b64(KEYS.wrap(broker, data_key)), "key_id": KEYS.current(broker)}


def unwrap(broker, wrapped, key_id):
    if KEYS.disabled(broker):
        raise PermissionError(f"key for {broker} is revoked")
    return KEYS.unwrap(broker, wrapped, key_id)


def read_sealed(sealed):
    data_key = unwrap(sealed["broker"], unb64(sealed["wrapped_key"]), sealed["key_id"])
    blob = unb64(sealed["sealed"])
    plain = AESGCM(data_key).decrypt(blob[:12], blob[12:], None)
    return {**sealed, **json.loads(plain)}


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "seal"
    if command == "seal":
        records = json.loads(read("data/claims/sealed-input.json"))
        sealed = [seal(dict(r), r["broker"]) for r in records]
        write("runs/sealed.json", json.dumps(sealed, indent=1))
        for s in sealed:
            print(f"{s['claim']} {s['broker']:9} key {s['key_id']}  sealed {len(s['sealed'])} chars, fields {SENSITIVE} removed")
    elif command == "revoke":
        KEYS.revoke(sys.argv[2])
        print(f"key for {sys.argv[2]} disabled")
    else:
        for s in json.loads(read("runs/sealed.json")):
            try:
                r = read_sealed(s)
                print(f"{r['claim']} {r['broker']:9} READ   iban {r['iban']}, notes: {r['notes'][:40]}...")
            except PermissionError as error:
                print(f"{s['claim']} {s['broker']:9} SEALED {error}; ciphertext kept ({len(s['sealed'])} chars)")
