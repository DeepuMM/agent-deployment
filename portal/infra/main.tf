data "azurerm_resource_group" "this" {
  name = var.resource_group_name
}

# ---------------------------------------------------------------- registry storage (private; Entra only, no keys)
resource "azurerm_storage_account" "registry" {
  name                            = "stagentreg${var.suffix}"
  resource_group_name             = data.azurerm_resource_group.this.name
  location                        = var.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  shared_access_key_enabled       = false
  allow_nested_items_to_be_public = false
  default_to_oauth_authentication = true
}

resource "azurerm_storage_container" "registry" { # agents.json, projects/<project>.json, docs/<agent>.md
  name                  = "registry"
  storage_account_id    = azurerm_storage_account.registry.id
  container_access_type = "private"
}

resource "azurerm_storage_container" "deployments" { # the registry API's deployment package (Flex Consumption)
  name                  = "deployments"
  storage_account_id    = azurerm_storage_account.registry.id
  container_access_type = "private"
}

# ---------------------------------------------------------------- registry API (Azure Functions, Flex Consumption)
resource "azurerm_service_plan" "registry_api" {
  name                = "asp-agent-registry-${var.suffix}"
  resource_group_name = data.azurerm_resource_group.this.name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_function_app_flex_consumption" "registry_api" {
  name                        = "func-agent-registry-${var.suffix}"
  resource_group_name         = data.azurerm_resource_group.this.name
  location                    = var.location
  service_plan_id             = azurerm_service_plan.registry_api.id
  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.registry.primary_blob_endpoint}${azurerm_storage_container.deployments.name}"
  storage_authentication_type = "SystemAssignedIdentity"
  runtime_name                = "python"
  runtime_version             = "3.12"
  maximum_instance_count      = 40
  instance_memory_in_mb       = 512
  https_only                  = true

  identity {
    type = "SystemAssigned"
  }

  app_settings = {
    AzureWebJobsStorage__accountName = azurerm_storage_account.registry.name
    REGISTRY_STORAGE_ACCOUNT         = azurerm_storage_account.registry.name
    REGISTRY_CONTAINER               = azurerm_storage_container.registry.name
  }

  site_config {}
}

# Role assignments (the function app's identity on the storage; the pipeline on the registry container) are made by
# an owner with portal/setup_access.sh: the pipeline identity can't assign roles, and Terraform here runs as it.

# ---------------------------------------------------------------- the site (self-hosted developer portal)
resource "azurerm_static_web_app" "portal" {
  name                = "swa-agent-portal-${var.suffix}"
  resource_group_name = data.azurerm_resource_group.this.name
  location            = var.site_location
  sku_tier            = "Standard" # Standard: custom Entra sign-in and a linked backend
  sku_size            = "Standard"

  lifecycle {
    ignore_changes = [app_settings] # AAD_CLIENT_ID / AAD_CLIENT_SECRET are set outside Terraform (no secret in state)
  }
}

# /api/* on the site goes to the registry API; the link also limits the function app to calls from the site.
resource "azurerm_static_web_app_function_app_registration" "registry_api" {
  static_web_app_id = azurerm_static_web_app.portal.id
  function_app_id   = azurerm_function_app_flex_consumption.registry_api.id
}
