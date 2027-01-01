# Alerts. Everything here is free except the one Scheduler job beyond the free three (not reached).
#
#   finops-cost-check   Cloud Scheduler calls /internal/cost-alert once a day at 09:00 IST.
#                       The app writes one WARNING log line per cloud whose cost jumped.
#   Cost jump           a log alert turns each line into an email
#   Dashboard errors    5 or more server errors in 5 minutes on the Cloud Run service
#   Check did not run   the daily call failed, so nobody would hear about a jump
#
# Why no uptime check: the dashboard sits behind Google sign-in, so an outside probe would
# only ever see the sign-in page. Server errors on the service are the signal instead.

data "google_cloud_run_v2_service" "web" {
  name     = var.cloud_run_service
  location = var.region
}

resource "google_service_account" "scheduler" {
  account_id   = "sa-finops-sched"
  display_name = "FinOps daily cost check (Cloud Scheduler)"
}

# The only thing this account may do: call the one Cloud Run service.
resource "google_cloud_run_v2_service_iam_member" "scheduler_invoker" {
  location = var.region
  name     = var.cloud_run_service
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "cost_check" {
  name             = "finops-cost-check"
  description      = "Daily cost-jump check for the FinOps dashboard"
  region           = var.region
  schedule         = "0 9 * * *"
  time_zone        = "Asia/Kolkata"
  attempt_deadline = "60s"

  retry_config {
    retry_count = 1
  }

  http_target {
    http_method = "POST"
    uri         = "${data.google_cloud_run_v2_service.web.uri}/internal/cost-alert"
    headers     = { "Content-Type" = "application/json" }
    body = base64encode(jsonencode({
      pct     = var.cost_jump_percent
      min_usd = var.cost_jump_min_usd
      days    = var.cost_check_days
    }))

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = data.google_cloud_run_v2_service.web.uri
    }
  }

  depends_on = [google_project_service.apis, google_cloud_run_v2_service_iam_member.scheduler_invoker]
}

resource "google_monitoring_notification_channel" "email" {
  display_name = "FinOps alerts (email)"
  type         = "email"
  labels       = { email_address = var.alert_email }

  depends_on = [google_project_service.apis]
}

resource "google_monitoring_alert_policy" "cost_jump" {
  display_name = "FinOps: cost jump"
  combiner     = "OR"

  conditions {
    display_name = "Daily cost jumped on a cloud"
    condition_matched_log {
      filter = "resource.type=\"cloud_run_revision\" AND jsonPayload.component=\"finops-cost-alert\" AND severity=WARNING"
      label_extractors = {
        cloud   = "EXTRACT(jsonPayload.cloud)"
        message = "EXTRACT(jsonPayload.message)"
      }
    }
  }

  alert_strategy {
    notification_rate_limit {
      period = "300s"
    }
    auto_close = "1800s"
  }

  documentation {
    mime_type = "text/markdown"
    content   = "A cloud's daily cost rose against its previous week. The labels above name the cloud and the change. Open the dashboard at https://${var.domain}, pick that cloud and look at Anomalies and Resources. Thresholds are set in Terraform (cost_jump_percent, cost_jump_min_usd, cost_check_days)."
  }

  notification_channels = [google_monitoring_notification_channel.email.id]
  depends_on            = [google_project_service.apis]
}

resource "google_monitoring_alert_policy" "dashboard_errors" {
  display_name = "FinOps: dashboard server errors"
  combiner     = "OR"

  conditions {
    display_name = "5 or more server errors in 5 minutes"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.cloud_run_service}\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class=\"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 4
      duration        = "0s"

      aggregations {
        alignment_period     = "300s"
        per_series_aligner   = "ALIGN_SUM"
        cross_series_reducer = "REDUCE_SUM"
      }
    }
  }

  alert_strategy {
    auto_close = "1800s"
  }

  documentation {
    mime_type = "text/markdown"
    content   = "The dashboard service returned 5 or more server errors in 5 minutes. Check Cloud Run logs for ${var.cloud_run_service} (Logs Explorer, severity ERROR). Common causes: the BigQuery view was changed, a bad deploy (roll back to the previous revision), or a permission was removed."
  }

  notification_channels = [google_monitoring_notification_channel.email.id]
  depends_on            = [google_project_service.apis]
}

resource "google_monitoring_alert_policy" "check_failed" {
  display_name = "FinOps: daily cost check did not run"
  combiner     = "OR"

  conditions {
    display_name = "Scheduler call to /internal/cost-alert failed"
    condition_matched_log {
      filter = "resource.type=\"cloud_scheduler_job\" AND resource.labels.job_id=\"finops-cost-check\" AND severity>=ERROR"
    }
  }

  alert_strategy {
    notification_rate_limit {
      period = "3600s"
    }
    auto_close = "1800s"
  }

  documentation {
    mime_type = "text/markdown"
    content   = "The daily cost check failed, so cost jumps would go unnoticed. Open Cloud Scheduler, job finops-cost-check, and read the last run's status. A 403 means the invoker role was removed; a 503 means the cost data could not be read."
  }

  notification_channels = [google_monitoring_notification_channel.email.id]
  depends_on            = [google_project_service.apis]
}
