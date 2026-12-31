# Existing storage, imported from what was built by hand.
# Review the first plan: any change shown on these three means a setting differs.

resource "google_storage_bucket" "raw" {
  name                        = "multihub-finops-raw-${var.project_number}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = var.labels

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_bigquery_dataset" "finops" {
  dataset_id                 = "multihub_finops"
  location                   = var.region
  delete_contents_on_destroy = false
  labels                     = var.labels

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_artifact_registry_repository" "images" {
  repository_id = "multihub-finops"
  location      = var.region
  format        = "DOCKER"
  description   = "FinOps dashboard images"
  labels        = var.labels
}
