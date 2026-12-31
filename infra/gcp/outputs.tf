output "load_balancer_ip" {
  description = "Point the finops A record at this address."
  value       = google_compute_global_address.ip.address
}

output "wif_provider" {
  description = "GitHub Actions variable GCP_WIF_PROVIDER."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "deploy_service_account" {
  description = "GitHub Actions variable GCP_DEPLOY_SA."
  value       = google_service_account.deploy.email
}

output "plan_service_account" {
  description = "GitHub Actions variable GCP_PLAN_SA."
  value       = google_service_account.plan.email
}
