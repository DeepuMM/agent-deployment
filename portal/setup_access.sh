#!/usr/bin/env bash
# Developer portal POC: the role assignments and the site's sign-in, made once per environment by an owner and an
# Entra admin (the pipeline has no rights to assign roles or change Entra). Run after portal/infra is applied.
#
#   portal/setup_access.sh <resource group> <suffix> <pipeline identity name>
#   portal/setup_access.sh az-rg-tst-model-npr-01 3471ad id-promptops-pipeline
#
# 1. registry API identity: Storage Blob Data Owner on the registry storage (Functions host storage, its deployment
#    package and the registry files it serves)
# 2. pipeline identity: Storage Blob Data Contributor on the "registry" container (agent-deploy publishes the files)
# 3. Entra app registration for the site's sign-in (single tenant), and its ID and secret in the site's settings.
#    The secret is stored only in the Static Web App's settings; rotate it yearly (re-run step 3).
set -euo pipefail
RG=${1:?resource group}; SUFFIX=${2:?suffix}; PIPELINE=${3:?pipeline identity name}
ST="stagentreg$SUFFIX"; API="func-agent-registry-$SUFFIX"; SITE="swa-agent-portal-$SUFFIX"
ST_ID=$(az storage account show -n "$ST" -g "$RG" --query id -o tsv)
API_MI=$(az functionapp show -n "$API" -g "$RG" --query identity.principalId -o tsv)
PIPE_MI=$(az identity show -n "$PIPELINE" -g "$RG" --query principalId -o tsv)

az role assignment create --assignee-object-id "$API_MI" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Owner" --scope "$ST_ID" -o none && echo "1. $API: Storage Blob Data Owner on $ST"
az role assignment create --assignee-object-id "$PIPE_MI" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" --scope "$ST_ID/blobServices/default/containers/registry" -o none \
  && echo "2. $PIPELINE: Storage Blob Data Contributor on $ST/registry"

HOST=$(az staticwebapp show -n "$SITE" -g "$RG" --query defaultHostname -o tsv)
APP=$(az ad app list --display-name "Agent portal ($SITE)" --query "[0].appId" -o tsv)
if [ -z "$APP" ]; then
  APP=$(az ad app create --display-name "Agent portal ($SITE)" --sign-in-audience AzureADMyOrg \
    --web-redirect-uris "https://$HOST/.auth/login/aad/callback" --enable-id-token-issuance true --query appId -o tsv)
fi
SECRET=$(az ad app credential reset --id "$APP" --display-name static-web-app --years 1 --query password -o tsv)
az staticwebapp appsettings set -n "$SITE" -g "$RG" --setting-names "AAD_CLIENT_ID=$APP" "AAD_CLIENT_SECRET=$SECRET" -o none
echo "3. sign-in: app $APP (redirect https://$HOST/.auth/login/aad/callback), settings stored on $SITE"
