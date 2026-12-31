# GCP Multi-Cloud Cost Hub

One cost view for AWS, Azure and Google Cloud, with GCP as the hub.

- `app/web`: dashboard (single page, self-hosted fonts, no external requests)
- `app/api`: small Flask service: serves the page, `/api/costs` from BigQuery and `/api/ask` (Gemini cost agent with fixed read-only tools)
- `app/Dockerfile`: container for Cloud Run
- `infra/gcp`: Terraform for the hub (service accounts, keyless GitHub sign-in, load balancer with IAP); see its README
- `.github/workflows/`: deploy on push to main and a read-only Terraform plan on pull requests, both keyless (Workload Identity Federation)
- `docs/snapshots/`: screenshots per cloud

The dashboard shows sample data until `/api/costs` returns live data.
