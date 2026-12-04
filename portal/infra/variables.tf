variable "subscription_id" {
  type        = string
  description = "Subscription of the resource group"
}

variable "resource_group_name" {
  type        = string
  description = "Existing resource group for the portal resources (the gateway's, in the POC)"
}

variable "location" {
  type        = string
  description = "Region of the storage and the registry API"
}

variable "site_location" {
  type        = string
  default     = "eastus2"
  description = "Region of the Static Web App (only some regions offer it)"
}

variable "suffix" {
  type        = string
  description = "Short, lowercase suffix that makes the names unique, e.g. the gateway's (3471ad)"
}
