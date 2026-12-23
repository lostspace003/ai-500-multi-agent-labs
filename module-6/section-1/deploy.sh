#!/usr/bin/env bash
# Part 1: image to Container Registry, app on Container Apps with a user-assigned identity. Run from labs/module-06.
set -euo pipefail
export MSYS_NO_PATHCONV=1                              # Git Bash on Windows: keep /subscriptions/... ids as they are
while IFS='=' read -r key value; do                  # read .env without sourcing it: the "<...>" placeholders
  [[ -z "$key" || "$key" == \#* ]] && continue         # the guide leaves in place are not valid shell
  export "$key=$value"
done < <(tr -d '\r' < .env)
APP=larkspur-claims-tools
az acr build --registry "$ACR_NAME" --image "$APP:1.1.0" --file Dockerfile . --no-logs --output none   # no log stream: it crashes the Windows CLI (cp1252); still waits
az identity create --name "id-$APP" --resource-group "$AZURE_RESOURCE_GROUP" --location "$AZURE_LOCATION" --output none
ID=$(az identity show --name "id-$APP" --resource-group "$AZURE_RESOURCE_GROUP" --query id --output tsv | tr -d '\r')
CLIENT_ID=$(az identity show --name "id-$APP" --resource-group "$AZURE_RESOURCE_GROUP" --query clientId --output tsv | tr -d '\r')
az containerapp env show --name "$CONTAINERAPPS_ENV" --resource-group "$AZURE_RESOURCE_GROUP" --output none 2>/dev/null || \
  az containerapp env create --name "$CONTAINERAPPS_ENV" --resource-group "$AZURE_RESOURCE_GROUP" --location "$AZURE_LOCATION" --output none
az containerapp show --name "$APP" --resource-group "$AZURE_RESOURCE_GROUP" --output none 2>/dev/null && \
  az containerapp update --name "$APP" --resource-group "$AZURE_RESOURCE_GROUP" --image "$ACR_NAME.azurecr.io/$APP:1.1.0" --output none || \
az containerapp create --name "$APP" --resource-group "$AZURE_RESOURCE_GROUP" --environment "$CONTAINERAPPS_ENV" \
  --image "$ACR_NAME.azurecr.io/$APP:1.1.0" --registry-server "$ACR_NAME.azurecr.io" --registry-identity "$ID" \
  --user-assigned "$ID" --ingress external --target-port 8080 --min-replicas 1 --max-replicas 5 \
  --env-vars "ENTRA_TENANT_ID=$ENTRA_TENANT_ID" "MCP_APP_ID=$MCP_APP_ID" "MCP_IDENTITY_CLIENT_ID=$CLIENT_ID" --output none
FQDN=$(az containerapp show --name "$APP" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.configuration.ingress.fqdn --output tsv | tr -d '\r')
echo "MCP_SERVER_URL=https://$FQDN/mcp"
curl -s "https://$FQDN/health"; echo
