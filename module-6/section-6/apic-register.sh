#!/usr/bin/env bash
# Part 6: register the MCP server and its versions in API Center, the registry of record. Run from labs/module-06.
set -euo pipefail
while IFS='=' read -r key value; do                  # read .env without sourcing it: the "<...>" placeholders
  [[ -z "$key" || "$key" == \#* ]] && continue         # the guide leaves in place are not valid shell
  export "$key=$value"
done < <(tr -d '\r' < .env)
az extension add --name apic-extension --upgrade --only-show-errors
az apic create --name "$API_CENTER_NAME" --resource-group "$AZURE_RESOURCE_GROUP" --location "$AZURE_LOCATION" --output none 2>/dev/null || true
az apic api create --resource-group "$AZURE_RESOURCE_GROUP" --service-name "$API_CENTER_NAME" \
  --api-id larkspur-claims-tools --title "Larkspur claims tools (MCP)" --type rest --output none   # the CLI has no mcp type; register as MCP in the portal (Assets > Register an asset > MCP server)
for entry in "0-9-0:retired" "1-0-0:production" "1-1-0:production" "2-0-0:preview"; do
  v="${entry%%:*}"; stage="${entry##*:}"
  az apic api version create --resource-group "$AZURE_RESOURCE_GROUP" --service-name "$API_CENTER_NAME" \
    --api-id larkspur-claims-tools --version-id "$v" --title "${v//-/.}" --lifecycle-stage "$stage" --output none
done
az apic api version list --resource-group "$AZURE_RESOURCE_GROUP" --service-name "$API_CENTER_NAME" \
  --api-id larkspur-claims-tools --query "[].{version:title, stage:lifecycleStage}" --output table
