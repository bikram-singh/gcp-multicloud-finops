# Keyless sign-in for GitHub Actions. No service account key exists anywhere.
# The provider only accepts tokens from this one repository, and each service
# account accepts exactly one kind of run:
#   deploy account: pushes to the main branch
#   plan account:   pull requests

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "finops-github"
  display_name              = "FinOps GitHub Actions"
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
    "attribute.event_name" = "assertion.event_name"
  }
  attribute_condition = "assertion.repository == \"${var.github_repo}\""

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

locals {
  wif_set_prefix = "principalSet://iam.googleapis.com/projects/${var.project_number}/locations/global/workloadIdentityPools/${google_iam_workload_identity_pool.github.workload_identity_pool_id}"
}

# The provider condition above already limits every token to this repository,
# so matching on the branch (or the event) here is enough.
resource "google_service_account_iam_member" "deploy_from_main" {
  service_account_id = google_service_account.deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "${local.wif_set_prefix}/attribute.ref/refs/heads/main"
}

resource "google_service_account_iam_member" "plan_from_pull_request" {
  service_account_id = google_service_account.plan.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "${local.wif_set_prefix}/attribute.event_name/pull_request"
}
