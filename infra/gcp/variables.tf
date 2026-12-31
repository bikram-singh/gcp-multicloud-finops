variable "project_id" {
  type    = string
  default = "multicloud-finops"
}

variable "project_number" {
  type    = string
  default = "831198532708"
}

variable "region" {
  type    = string
  default = "asia-south1"
}

variable "domain" {
  description = "Public name of the dashboard. The DNS record is added by hand."
  type        = string
  default     = "finops.gcpcloudhub.in"
}

variable "admin_user" {
  description = "The one person allowed through IAP."
  type        = string
  default     = "admin@gcpcloudhub.in"
}

variable "github_repo" {
  description = "owner/name of the GitHub repository allowed to use Workload Identity Federation."
  type        = string
  default     = "bikram-singh/gcp-multicloud-finops"
}

variable "cloud_run_service" {
  description = "Deployed by GitHub Actions, not managed here."
  type        = string
  default     = "multihub-finops-web"
}

variable "state_bucket" {
  description = "Bucket that holds the Terraform state (created by hand, see README.md)."
  type        = string
  default     = "multihub-finops-tfstate-831198532708"
}

variable "labels" {
  type = map(string)
  default = {
    app   = "multihub-finops"
    owner = "bikram"
  }
}
