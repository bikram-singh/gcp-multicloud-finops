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

variable "alert_email" {
  description = "Where cost and error alerts are sent. Set it in terraform.tfvars (git-ignored), never in code."
  type        = string
}

variable "cost_jump_percent" {
  description = "Flag a cloud when its daily average rose by at least this many percent."
  type        = number
  default     = 50
}

variable "cost_jump_min_usd" {
  description = "...and by at least this many dollars a day (ignores tiny amounts)."
  type        = number
  default     = 1
}

variable "cost_check_days" {
  description = "Recent full days compared with the 7 full days before them."
  type        = number
  default     = 3
}
