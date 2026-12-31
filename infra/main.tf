terraform {
  required_version = ">= 1.10"
  backend "s3" {
    key          = "atlas/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.90" }
  }
}
variable "admin_cidr" {
  type = string
  validation {
    condition     = can(cidrnetmask(var.admin_cidr)) && endswith(var.admin_cidr, "/32")
    error_message = "Indiquer votre IPv4 publique suivie de /32."
  }
}
variable "public_key" { type = string }
module "cluster" {
  source     = "./modules/node"
  public_key = var.public_key
  admin_cidr = var.admin_cidr
}
output "ip" { value = module.cluster.ip }
