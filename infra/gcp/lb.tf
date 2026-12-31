# Public address for the dashboard: global load balancer with Google sign-in (IAP).
# Cost is about 60 to 70 rupees a day, so this file is the first thing removed at teardown.
# The DNS record (finops A record) lives in the shared zone and is added by hand.

resource "google_compute_global_address" "ip" {
  name = "finops-ip"
}

resource "google_compute_region_network_endpoint_group" "neg" {
  name                  = "finops-neg"
  region                = var.region
  network_endpoint_type = "SERVERLESS"

  cloud_run {
    service = var.cloud_run_service
  }
}

resource "google_compute_backend_service" "backend" {
  name                  = "finops-backend"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  protocol              = "HTTP"

  connection_draining_timeout_sec = 0

  backend {
    group = google_compute_region_network_endpoint_group.neg.id
  }

  iap {
    enabled = true
  }
}

resource "google_compute_url_map" "map" {
  name            = "finops-map"
  default_service = google_compute_backend_service.backend.id
}

resource "google_compute_managed_ssl_certificate" "cert" {
  name = "finops-cert"

  managed {
    domains = [var.domain]
  }
}

resource "google_compute_target_https_proxy" "proxy" {
  name             = "finops-proxy"
  url_map          = google_compute_url_map.map.id
  ssl_certificates = [google_compute_managed_ssl_certificate.cert.id]
}

resource "google_compute_global_forwarding_rule" "https" {
  name                  = "finops-fr"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  ip_address            = google_compute_global_address.ip.id
  ip_protocol           = "TCP"
  port_range            = "443"
  target                = google_compute_target_https_proxy.proxy.id
}

# Who may open the dashboard.
resource "google_iap_web_backend_service_iam_member" "owner" {
  project             = var.project_id
  web_backend_service = google_compute_backend_service.backend.name
  role                = "roles/iap.httpsResourceAccessor"
  member              = "user:${var.admin_user}"
}

# IAP calls Cloud Run on the user's behalf.
resource "google_cloud_run_v2_service_iam_member" "iap_invoker" {
  location = var.region
  name     = var.cloud_run_service
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${var.project_number}@gcp-sa-iap.iam.gserviceaccount.com"
}
