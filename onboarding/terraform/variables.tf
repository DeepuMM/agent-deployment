variable "environment" {
  description = "Environment name (dev, uat, prd): a project deploys to the environments its project.yaml lists."
  type        = string
  default     = "dev"
}

variable "project" {
  description = "Project folder name under projects/ (also the Foundry project name)."
  type        = string
}

variable "projects_dir" {
  description = "Folder holding <project>/project.yaml. Empty: the repository's projects/ folder (tests point it at fixtures)."
  type        = string
  default     = ""
}

variable "inference_api_version" {
  description = "Azure OpenAI API version the agents' connection uses for chat completions."
  type        = string
  default     = "2024-10-21"
}

# Platform coordinates of the environment: GitHub environment variables (model-<environment>), passed by the workflow
# as TF_VAR_*. Nothing about an environment is kept in this repository.
variable "apim_subscription_id" {
  description = "Subscription of the AI gateway (APIM). GitHub variable APIM_SUBSCRIPTION_ID."
  type        = string
}

variable "apim_resource_group" {
  description = "Resource group of the AI gateway. GitHub variable APIM_RESOURCE_GROUP."
  type        = string
}

variable "apim_name" {
  description = "The AI gateway (APIM instance). GitHub variable APIM_NAME."
  type        = string
}

variable "models_product" {
  description = "APIM product the project's model and tool APIs are added to. GitHub variable MODELS_PRODUCT."
  type        = string
  default     = "platform-models"
}

variable "foundry_subscription_id" {
  description = "Subscription of the environment's agent Foundry account. GitHub variable FOUNDRY_SUBSCRIPTION_ID."
  type        = string
}

variable "foundry_resource_group" {
  description = "Resource group of the agent Foundry account. GitHub variable FOUNDRY_RESOURCE_GROUP."
  type        = string
}

variable "foundry_account" {
  description = "The agent Foundry account holding the projects. GitHub variable FOUNDRY_ACCOUNT."
  type        = string
}

variable "foundry_user_assigned_identity_id" {
  description = "Resource ID of the existing user-assigned managed identity the Foundry projects run as. GitHub variable FOUNDRY_USER_ASSIGNED_IDENTITY_ID."
  type        = string

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourcegroups/[^/]+/providers/microsoft\\.managedidentity/userassignedidentities/[^/]+$", var.foundry_user_assigned_identity_id))
    error_message = "foundry_user_assigned_identity_id must be the resource ID of a user-assigned managed identity: /subscriptions/<id>/resourceGroups/<rg>/providers/Microsoft.ManagedIdentity/userAssignedIdentities/<name>."
  }
}

variable "foundry_account_capability_host" {
  description = "Existing account capability host name. Set with all three connection names to enable the project's standard agent setup."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition = (
      alltrue([for v in [var.foundry_account_capability_host, var.foundry_thread_storage_connection, var.foundry_storage_connection, var.foundry_vector_store_connection] : v == ""]) ||
      alltrue([for v in [var.foundry_account_capability_host, var.foundry_thread_storage_connection, var.foundry_storage_connection, var.foundry_vector_store_connection] : trimspace(v) != "" && v == trimspace(v)])
    )
    error_message = "Set foundry_account_capability_host, foundry_thread_storage_connection, foundry_storage_connection and foundry_vector_store_connection together, without surrounding whitespace, or leave all four empty for basic setup."
  }
}

variable "foundry_thread_storage_connection" {
  description = "Existing Cosmos DB connection name available to the project for agent threads. GitHub variable FOUNDRY_THREAD_STORAGE_CONNECTION."
  type        = string
  default     = ""
  nullable    = false
}

variable "foundry_storage_connection" {
  description = "Existing Azure Storage connection name available to the project for agent files. GitHub variable FOUNDRY_STORAGE_CONNECTION."
  type        = string
  default     = ""
  nullable    = false
}

variable "foundry_vector_store_connection" {
  description = "Existing Azure AI Search connection name available to the project for vector stores. GitHub variable FOUNDRY_VECTOR_STORE_CONNECTION."
  type        = string
  default     = ""
  nullable    = false
}

variable "platform_environments" {
  description = "The stages the platform offers, comma-separated (repository variable PLATFORM_ENVIRONMENTS); a project's environments only restricts them."
  type        = string
  default     = "dev"
}
