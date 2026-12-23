"""Part 1: the intended access matrix against the role assignments Azure reports.
Run: python section-1/identities.py [--fix]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import json  # noqa: E402
from collections import defaultdict  # noqa: E402

import yaml  # noqa: E402

from common.util import read  # noqa: E402

MATRIX = yaml.safe_load(read("access.yaml"))["agents"]
ACTUAL = json.loads(read("data/role-assignments.json"))      # az role assignment list + az cosmosdb sql role assignment list
BROAD = {"Owner", "Contributor", "User Access Administrator"}


def wanted():
    return {(a["identity"], r["scope"], r["role"]) for a in MATRIX.values() for r in a["roles"]}


def granted():
    return {(g["principalName"], g["scope"], g["roleDefinitionName"]) for g in ACTUAL}


def drift():
    want, have = wanted(), granted()
    excess, missing = sorted(have - want), sorted(want - have)
    owners = defaultdict(set)
    for name, agent in MATRIX.items():
        owners[agent["identity"]].add(name)
    shared = {i: sorted(n) for i, n in owners.items() if len(n) > 1}
    broad = [g for g in excess if g[2] in BROAD]
    return excess, missing, shared, broad


def short(scope):
    return scope.split("/")[-1]


def fix(action, identity, scope, role):
    principal = f'"$(az identity show -n {identity} -g $RG --query principalId -o tsv)"'
    if role.startswith("Cosmos DB Built-in"):   # Cosmos DB data-plane role: its own command, scope /dbs/<db>/colls/<container>
        account, path = scope.split("/databaseAccounts/")[1].split("/", 1)
        if action == "delete":
            ids = [g["id"] for g in ACTUAL if (g["principalName"], g["scope"], g["roleDefinitionName"]) == (identity, scope, role)]
            return f'az cosmosdb sql role assignment delete --account-name {account} -g $RG --role-assignment-id "{ids[0].split("/")[-1]}" --yes'
        return (f'az cosmosdb sql role assignment create --account-name {account} -g $RG --role-definition-name "{role}" '
                f'--principal-id {principal} --scope "/{path}"')
    if action == "delete":
        return f'az role assignment delete --assignee {principal} --role "{role}" --scope "{scope}"'
    return f'az role assignment create --assignee-object-id {principal} --assignee-principal-type ServicePrincipal --role "{role}" --scope "{scope}"'


if __name__ == "__main__":
    excess, missing, shared, broad = drift()
    for identity, scope, role in excess:
        print(f"EXCESS   {identity:26} {role:38} on {short(scope)}{'   <- broad' if role in BROAD else ''}")
    for identity, scope, role in missing:
        print(f"MISSING  {identity:26} {role:38} on {short(scope)}")
    for identity, names in shared.items():
        print(f"SHARED   {identity} used by {', '.join(names)}")
    if "--fix" in sys.argv:
        print("\n# fix (section-1/assign.sh shows the same commands)")
        for identity, scope, role in excess:
            print(fix("delete", identity, scope, role))
        for identity, scope, role in missing:
            print(fix("create", identity, scope, role))
        for identity, names in shared.items():
            for name in (n for n in names if f"id-{n}" != identity):
                print(f"# SHARED: create id-{name} and point {name} at it in access.yaml")
    sys.exit(1 if excess or missing or shared else 0)
