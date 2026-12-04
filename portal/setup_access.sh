#!/usr/bin/env bash
# Agent registry: the two role assignments on the registry container, made once per environment by an owner (the
# pipeline identity can't assign roles). Run after portal/infra is applied.
#
#   portal/setup_access.sh <resource group> <REGISTRY_STORAGE_ACCOUNT> <pipeline identity name> <APIM name>
#   portal/setup_access.sh az-rg-tst-model-npr-01 stagentreg3471ad id-promptops-pipeline apim-agents-3471ad
#
# 1. pipeline identity: Storage Blob Data Contributor (agent-deploy publishes each project's registry file)
# 2. APIM's system-assigned identity: Storage Blob Data Reader (the gateway's agent-registry API reads the files for
#    the developer portal's Agent registry widget)
set -euo pipefail
RG=${1:?resource group}; ST=${2:?registry storage account}; PIPELINE=${3:?pipeline identity name}; APIM=${4:?APIM name}
SCOPE="$(az storage account show -n "$ST" -g "$RG" --query id -o tsv)/blobServices/default/containers/registry"
PIPE_MI=$(az identity show -n "$PIPELINE" -g "$RG" --query principalId -o tsv)
APIM_MI=$(az apim show -n "$APIM" -g "$RG" --query identity.principalId -o tsv)

az role assignment create --assignee-object-id "$PIPE_MI" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" --scope "$SCOPE" -o none && echo "1. $PIPELINE: Storage Blob Data Contributor on $ST/registry"
az role assignment create --assignee-object-id "$APIM_MI" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" --scope "$SCOPE" -o none && echo "2. $APIM: Storage Blob Data Reader on $ST/registry"
