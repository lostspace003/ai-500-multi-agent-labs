"""Part 5: dev, staging, production isolated by construction, and a check that proves it.
Run: python section-5/environments.py"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from collections import defaultdict  # noqa: E402

import yaml  # noqa: E402

from common.manifests import read  # noqa: E402

CONFIG = yaml.safe_load(read("environments.yaml"))
ENVS, REPO = CONFIG["environments"], CONFIG["repository"]
UNIQUE = ["foundry", "key_vault", "identity", "cosmos"]
DATA = {"development": "synthetic", "staging": "anonymized", "production": "real"}


def shared(envs):
    issues = []
    for field in UNIQUE:
        seen = defaultdict(list)
        for name, env in envs.items():
            seen[env[field]].append(name)
        issues += [f"{field} {value} shared by {', '.join(names)}"
                   for value, names in seen.items() if len(names) > 1]
    return issues


def rules(envs, repo):
    issues = []
    for name, env in envs.items():
        if env["oidc_subject"] != f"repo:{repo}:environment:{name}":
            issues.append(f"{name}: OIDC subject {env['oidc_subject']}")
        if env["data"] != DATA[name]:
            issues.append(f"{name}: data {env['data']}")
    if not envs["production"].get("required_reviewers"):
        issues.append("production: no required reviewers")
    return issues


if __name__ == "__main__":
    for name, env in ENVS.items():
        print(f"{name:12} {env['foundry']:12} {env['key_vault']:11} {env['identity']:18} data={env['data']}")
    issues = shared(ENVS) + rules(ENVS, REPO)
    print("\n" + ("\n".join(f"ISOLATION: {i}" for i in issues) if issues else "isolated: no shared resources, subjects and data classes in order"))
    sys.exit(1 if issues else 0)
