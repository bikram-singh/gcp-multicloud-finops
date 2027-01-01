# APIs, service accounts and their roles. Roles are added one by one (additive),
# so nothing that was granted by hand is removed.

locals {
  apis = [
    "artifactregistry.googleapis.com",
    "aiplatform.googleapis.com",
    "bigquery.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "cloudscheduler.googleapis.com",
    "compute.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "iap.googleapis.com",
    "monitoring.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "storage.googleapis.com",
    "storagetransfer.googleapis.com",
    "sts.googleapis.com",
  ]
  sa_domain = "${var.project_id}.iam.gserviceaccount.com"
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

# ---- service accounts ----

resource "google_service_account" "api" {
  account_id   = "sa-finops-api"
  display_name = "FinOps API (Cloud Run)"
}

resource "google_service_account" "transfer" {
  account_id   = "sa-finops-transfer"
  display_name = "FinOps storage transfer"
}

resource "google_service_account" "deploy" {
  account_id   = "sa-finops-ci"
  display_name = "FinOps CI (GitHub Actions)"
}

resource "google_service_account" "plan" {
  account_id   = "sa-finops-plan"
  display_name = "FinOps Terraform plan (GitHub Actions, read only)"
}

# ---- the app: reads BigQuery, calls Gemini ----

resource "google_project_iam_member" "api_bq_jobs" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.api.email}"
}

resource "google_project_iam_member" "api_vertex" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.api.email}"
}

# ---- deploy account: push an image, update one service, nothing else ----

resource "google_artifact_registry_repository_iam_member" "deploy_push" {
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_cloud_run_v2_service_iam_member" "deploy_update" {
  location = var.region
  name     = var.cloud_run_service
  role     = "roles/run.developer"
  member   = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_service_account_iam_member" "deploy_act_as_api" {
  service_account_id = google_service_account.api.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deploy.email}"
}

# ---- plan account: read only, so a pull request can show a plan ----

resource "google_project_iam_member" "plan_read" {
  for_each = toset([
    "roles/viewer",
    "roles/iam.securityReviewer",
    "roles/bigquery.metadataViewer",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.plan.email}"
}

resource "google_storage_bucket_iam_member" "plan_state_read" {
  bucket = var.state_bucket
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.plan.email}"
}
