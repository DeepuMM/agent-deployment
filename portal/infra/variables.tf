variable "subscription_id" {
  type        = string
  description = "Subscription of the resource group (AZURE_SUBSCRIPTION_ID)"
}

variable "resource_group_name" {
  type        = string
  description = "Existing resource group for the registry storage (APIM_RESOURCE_GROUP: next to the gateway)"
}

variable "storage_account_name" {
  type        = string
  description = "Name of the registry storage account (GitHub variable REGISTRY_STORAGE_ACCOUNT)"
}

variable "location" {
  type        = string
  default     = null
  description = "Region of the storage; default: the resource group's"
}
