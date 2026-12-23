#!/usr/bin/env bash
# Part 5: one user-assigned identity per environment, each trusting exactly one GitHub environment. Run from labs/module-09.
set -euo pipefail
REPO="${GITHUB_REPOSITORY:-larkspur/claims-agents}"
for ENV in development staging production; do
  RG="rg-ai500-${ENV:0:4}"; ID="id-lk-deploy-${ENV:0:4}"
  az identity create --name "$ID" --resource-group "$RG" --output none
  az identity federated-credential create --name "github-$ENV" --identity-name "$ID" --resource-group "$RG" \
    --issuer https://token.actions.githubusercontent.com --audiences api://AzureADTokenExchange \
    --subject "repo:$REPO:environment:$ENV" --output none
  echo "$ENV: AZURE_CLIENT_ID=$(az identity show --name "$ID" --resource-group "$RG" --query clientId -o tsv)  (set as an environment variable in GitHub)"
done
# rollback.yml runs in production-rollback (no wait timer, no reviewers): the production identity trusts it too.
az identity federated-credential create --name github-production-rollback --identity-name id-lk-deploy-prod \
  --resource-group rg-ai500-prod --issuer https://token.actions.githubusercontent.com \
  --audiences api://AzureADTokenExchange --subject "repo:$REPO:environment:production-rollback" --output none
echo "production-rollback: the same AZURE_CLIENT_ID as production"
