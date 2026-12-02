# The environment's agent Foundry account (owned by the gateway repository's platform stack): its location for the
# project.
data "azapi_resource" "agents_account" {
  type        = "Microsoft.CognitiveServices/accounts@2025-06-01"
  resource_id = local.account_id
}

data "azapi_resource" "account_capability_host" {
  count       = var.foundry_account_capability_host != "" ? 1 : 0
  type        = "Microsoft.CognitiveServices/accounts/capabilityHosts@2025-06-01"
  resource_id = "${local.account_id}/capabilityHosts/${var.foundry_account_capability_host}"
}

data "azurerm_api_management" "this" {
  name                = local.env.gateway.apim_name
  resource_group_name = local.env.gateway.resource_group
}

# Shared policy fragments on the gateway (deployed by gateway-policy-deployment): the model API policy includes them.
data "azapi_resource_list" "policy_fragments" {
  type                   = "Microsoft.ApiManagement/service/policyFragments@2024-05-01"
  parent_id              = data.azurerm_api_management.this.id
  response_export_values = ["value"]
}

# All named values of the gateway: the model registry (model-meta-*) and every project's limits (model-limit-*).
data "azapi_resource_list" "named_values" {
  type                   = "Microsoft.ApiManagement/service/namedValues@2024-05-01"
  parent_id              = data.azurerm_api_management.this.id
  response_export_values = ["value"]
}
