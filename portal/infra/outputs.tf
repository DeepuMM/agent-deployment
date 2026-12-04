output "registry_storage_account" {
  value       = azurerm_storage_account.registry.name
  description = "GitHub variable REGISTRY_STORAGE_ACCOUNT (agent-<env>)"
}

output "registry_api_name" {
  value       = azurerm_function_app_flex_consumption.registry_api.name
  description = "GitHub variable PORTAL_REGISTRY_API (agent-<env>)"
}

output "portal_site_name" {
  value       = azurerm_static_web_app.portal.name
  description = "GitHub variable PORTAL_SITE_NAME (agent-<env>)"
}

output "portal_url" {
  value = "https://${azurerm_static_web_app.portal.default_host_name}"
}
