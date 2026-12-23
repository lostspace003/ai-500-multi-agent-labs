#!/usr/bin/env bash
# Part 2: vector search on, the database, three containers, and your data-plane role. Run from labs/module-08.
set -euo pipefail
export MSYS_NO_PATHCONV=1                           # Git Bash on Windows: keep /policyholder_id as written
set -a; source .env; set +a
RG="$AZURE_RESOURCE_GROUP"; ACC="$COSMOS_ACCOUNT"; DB="${COSMOS_DATABASE:-larkspur}"
CAPS=$(az cosmosdb show --resource-group "$RG" --name "$ACC" --query "capabilities[].name" --output tsv | tr -d '\r')
case " $(echo $CAPS) " in
  *" EnableNoSQLVectorSearch "*) ;;                # already on
  *) az cosmosdb update --resource-group "$RG" --name "$ACC" --capabilities $CAPS EnableNoSQLVectorSearch --output none ;;
esac                                               # --capabilities replaces the list, so the ones already on are kept
az cosmosdb sql database create --resource-group "$RG" --account-name "$ACC" --name "$DB" --output none 2>/dev/null || true
az cosmosdb sql container create --resource-group "$RG" --account-name "$ACC" --database-name "$DB" \
  --name memories --partition-key-path /policyholder_id --ttl -1 \
  --idx @section-2/index-policy.json --vector-embeddings @section-2/vector-policy.json --output none
for name in audit archive; do
  az cosmosdb sql container create --resource-group "$RG" --account-name "$ACC" --database-name "$DB" \
    --name "$name" --partition-key-path /policyholder_id --ttl -1 --output none
done
ME=$(az ad signed-in-user show --query id --output tsv)
az cosmosdb sql role assignment create --resource-group "$RG" --account-name "$ACC" --scope "/" \
  --principal-id "$ME" --role-definition-id 00000000-0000-0000-0000-000000000002 --output none 2>/dev/null || true
echo "memories, audit, archive ready in $ACC/$DB"
