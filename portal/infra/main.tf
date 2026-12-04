data "azurerm_resource_group" "this" {
  name = var.resource_group_name
}

# ---------------------------------------------------------------- registry storage (private; Entra only, no keys)
resource "azurerm_storage_account" "registry" {
  name                            = var.storage_account_name
  resource_group_name             = data.azurerm_resource_group.this.name
  location                        = coalesce(var.location, data.azurerm_resource_group.this.location)
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  shared_access_key_enabled       = false
  allow_nested_items_to_be_public = false
  default_to_oauth_authentication = true
}

resource "azurerm_storage_container" "registry" { # projects/<project>.json and docs/<agent>.md (agent_registry.py publish)
  name                  = "registry"
  storage_account_id    = azurerm_storage_account.registry.id
  container_access_type = "private"
}
