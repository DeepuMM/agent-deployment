# Agent registry storage: the files agent-deploy publishes and the gateway's agent-registry API reads (managed portal widget).
# Applied with Contributor on the resource group; the role assignments are portal/setup_access.sh (an owner). E.g.
#   terraform -chdir=portal/infra init -backend-config=... && terraform -chdir=portal/infra apply -var-file=dev.tfvars
terraform {
  required_version = ">= 1.9"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 4.2, < 5.0"
    }
  }
  backend "azurerm" {}
}

provider "azurerm" {
  features {}
  storage_use_azuread = true
  subscription_id     = var.subscription_id
}
