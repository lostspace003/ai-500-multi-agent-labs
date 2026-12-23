#!/usr/bin/env bash
# Part 1: one identity per agent, then the roles from access.yaml. Cosmos DB data-plane roles use az cosmosdb sql role assignment.
set -euo pipefail
RG="${AZURE_RESOURCE_GROUP:-rg-ai500-prod}"
for AGENT in claims-tools coverage-specialist damage-specialist bi-specialist fraud-specialist claims-assessor compliance-supervisor claims-intake; do
  az identity create --name "id-$AGENT" --resource-group "$RG" --output none
done
mkdir -p runs
echo "RG=$RG" > runs/fix.sh
python section-1/identities.py --fix | grep -E '^(az |# SHARED)' >> runs/fix.sh || true
echo "review runs/fix.sh, then: bash runs/fix.sh"
