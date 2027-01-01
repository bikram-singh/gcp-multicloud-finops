# GCP Multi-Cloud Cost Hub

One cost view for AWS, Azure and Google Cloud, with GCP as the hub.

- `app/web`: dashboard (single page, self-hosted fonts, no external requests)
- `app/api`: small Flask service: serves the page, `/api/costs` from BigQuery (with per-cloud data freshness and budgets from the `budgets` table), `/api/ask` (Gemini cost agent with nine fixed read-only tools, including a month-end forecast, savings leads and tag coverage) and `/internal/cost-alert` (daily cost-jump check)
- `app/tests`: automatic tests (ask-box limits, data cleaning, alert rules, security headers); they run before every deploy
- `app/Dockerfile`: container for Cloud Run
- `infra/gcp`: Terraform for the hub (service accounts, keyless GitHub sign-in, load balancer with IAP); see its README
- `.github/workflows/`: tests on every pull request and push, deploy after the tests pass on main, a read-only Terraform plan on pull requests (both keyless, Workload Identity Federation), and a CodeQL scan; `dependabot.yml` opens weekly update pull requests
- `docs/snapshots/`: screenshots per cloud

The dashboard shows sample data until `/api/costs` returns live data.

## Alerts

Cloud Scheduler calls `/internal/cost-alert` every day at 09:00 IST. If a cloud's daily cost rose by
50% and at least $1 a day (last 3 full days against the 7 before), an email goes out. Another email
goes out on 5 or more server errors in 5 minutes, or if the daily check itself fails. All of it is in
`infra/gcp/monitoring.tf`; the address is set in the git-ignored `infra/gcp/terraform.tfvars`.
