terraform {
  required_version = ">= 1.7"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0, < 8.13"
    }
  }

  # Bucket and prefix are passed at init time, see README.md.
  backend "gcs" {}
}

provider "google" {
  project = var.project_id
  region  = var.region
}
