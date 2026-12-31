# Infrastructure for GCP Multi-Cloud Cost Hub (Terraform)

What this manages: APIs, four service accounts and their roles, keyless sign-in for GitHub
Actions (Workload Identity Federation), the raw bucket, the BigQuery dataset, the image
repository, and the load balancer with Google sign-in (IAP) in front of Cloud Run.

What it leaves alone, on purpose:

- The Cloud Run service itself. GitHub Actions deploys it (image only), so Terraform never fights it.
- The `finops` DNS record. The zone is in the AgentOps project, so it is added by hand.
- AWS and Azure resources, the transfer jobs, the external tables and the view (SQL in the guide).

## First time (run by hand, as admin@gcpcloudhub.in)

1. Create the state bucket once:

       gcloud storage buckets create gs://multihub-finops-tfstate-831198532708 --project=multicloud-finops --location=asia-south1 --uniform-bucket-level-access --public-access-prevention
       gcloud storage buckets update gs://multihub-finops-tfstate-831198532708 --project=multicloud-finops --versioning

2. From this folder:

       terraform fmt
       terraform init -backend-config="bucket=multihub-finops-tfstate-831198532708" -backend-config="prefix=gcp"
       terraform plan -out tfplan

3. Read the plan. Imports of existing things should show "will be imported". A change on an
   imported bucket, dataset or load balancer part means a setting differs: fix the `.tf` file
   to match what exists (or accept the change on purpose). Never apply a plan that shows a
   destroy you did not expect.
4. `terraform apply tfplan`
5. In the GitHub repository: Settings, Secrets and variables, Actions, Variables. Add
   `GCP_WIF_PROVIDER`, `GCP_DEPLOY_SA`, `GCP_PLAN_SA` (values from `terraform output`) and
   `TF_STATE_BUCKET`. These are names, not secrets.
6. Delete `imports.tf` in a later commit.

## Teardown

`terraform destroy -target=...` for the load balancer parts first (`lb.tf`), because that is
the only part that costs money every day. Delete the `finops` DNS record by hand.
`prevent_destroy` on the bucket and dataset is intentional: remove it in code when you mean it.
