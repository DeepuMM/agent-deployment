output "registry_storage_account" {
  value       = azurerm_storage_account.registry.name
  description = "GitHub variable REGISTRY_STORAGE_ACCOUNT (agent-<env>)"
}
