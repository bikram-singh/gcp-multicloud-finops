# GCP Cloud Multi-Hub: FinOps

One cost view for AWS, Azure and Google Cloud, with GCP as the hub.

- `app/web`: dashboard (single page, self-hosted fonts, no external requests)
- `app/api`: small Flask service that serves the page and `/api/costs` from BigQuery
- `app/Dockerfile`: container for Cloud Run
- `infra/`: Terraform per cloud (added step by step)
- `.github/workflows/`: GitHub Actions with keyless Workload Identity Federation
- `docs/snapshots/`: screenshots per cloud

The dashboard shows sample data until `/api/costs` returns live data.
