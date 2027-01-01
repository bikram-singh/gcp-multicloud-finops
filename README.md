<div align="center">

# 📊 GCP Multi-Cloud Cost Hub

### One Cost View for AWS, Azure and Google Cloud, Built on Google Cloud

### BigQuery · Storage Transfer Service · Cloud Run · Gemini · Load Balancer with IAP · Terraform · Keyless CI/CD

[![Status](https://img.shields.io/badge/Status-Live-brightgreen)](#-results)
[![Terraform](https://img.shields.io/badge/Terraform-1.7%2B-844FBA?logo=terraform&logoColor=white)](infra/gcp)
[![Google Cloud](https://img.shields.io/badge/Google%20Cloud-Hub-4285F4?logo=googlecloud&logoColor=white)](https://cloud.google.com)
[![AWS](https://img.shields.io/badge/AWS-Billing%20source-FF9900?logo=amazonwebservices&logoColor=white)](https://aws.amazon.com)
[![Azure](https://img.shields.io/badge/Azure-Billing%20source-0078D4?logo=microsoftazure&logoColor=white)](https://azure.microsoft.com)
[![BigQuery](https://img.shields.io/badge/BigQuery-One%20cost%20view-669DF6?logo=googlebigquery&logoColor=white)](#-the-common-cost-view)
[![Cloud Run](https://img.shields.io/badge/Cloud%20Run-Dashboard%20and%20API-4285F4?logo=googlecloud&logoColor=white)](app)
[![Gemini](https://img.shields.io/badge/Gemini-Ask%20box-8E75B2?logo=googlegemini&logoColor=white)](#-the-dashboard)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](app/api)
[![Docker](https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white)](app/Dockerfile)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/deploy.yml)
[![OIDC](https://img.shields.io/badge/Auth-Keyless%20%28Workload%20Identity%29-FF6D00)](#-cicd-keyless)
[![Tests](https://img.shields.io/badge/Tests-73%20passing-brightgreen)](app/tests)
[![IAP](https://img.shields.io/badge/Access-Google%20sign--in%20%28IAP%29-4285F4?logo=googlecloud&logoColor=white)](#-security)
[![FOCUS](https://img.shields.io/badge/Schema-FOCUS-0B7285)](#-the-common-cost-view)

![Architecture: AWS and Azure send daily billing files to Google Cloud, where BigQuery, Cloud Run and Gemini turn them into one dashboard](docs/images/architecture.png)

</div>

---

*A team that runs workloads on three clouds gets three separate bills in three different formats. This project puts all three in one place. AWS and Azure only write their daily billing files. Everything else, the storage, the database, the dashboard, the alerts and the AI helper, runs on Google Cloud, and all of it is built as code.*

---

## 📋 Table of Contents

- [🎯 The Problem](#-the-problem)
- [💡 The Answer in 60 Seconds](#-the-answer-in-60-seconds)
- [🏆 Results](#-results)
- [🧭 Architecture](#-architecture)
- [🧰 Tools and Technology](#-tools-and-technology)
- [🧱 What Was Built](#-what-was-built)
- [🚦 The Build Order](#-the-build-order)
- [🖥 The Dashboard](#-the-dashboard)
- [🔔 Alerts](#-alerts)
- [🔁 CI/CD: Keyless](#-cicd-keyless)
- [🔐 Security](#-security)
- [💰 Cost](#-cost)
- [⚠️ Known Limits](#-known-limits)
- [🚀 Reproduce It](#-reproduce-it)
- [🧹 Clean Up](#-clean-up)
- [📖 Glossary](#-glossary)
- [📸 Screenshots](#-screenshots)
- [📁 Repository Layout](#-repository-layout)

---

## 🎯 The Problem

Each cloud reports cost in its own way:

| Cloud | Names the same thing | Tags | Delivery |
|---|---|---|---|
| **AWS** | Service, usage type | Only after they are activated as cost allocation tags | Report files in S3 |
| **Azure** | Meter, resource group | Tags inside the export | Export files in a storage account |
| **Google Cloud** | SKU, service | Labels | Export into BigQuery |

So the questions a finance or platform team asks are hard to answer in one go:

- **What did we spend this month, across all three clouds?**
- **Which resources have no owner or environment tag?**
- **Did a cost jump yesterday, and where?**

And the answer has to be **secure** (billing data is sensitive), **cheap to run**, and **rebuildable from code**.

---

## 💡 The Answer in 60 Seconds

1. **Let each cloud write its billing files.** AWS writes its cost report to S3 and Azure writes its cost export to a storage account. Google Cloud writes its own export into BigQuery.
2. **Copy the files to Google Cloud.** Storage Transfer Service copies both buckets into one Cloud Storage bucket, once a day each.
3. **Read the files as tables.** BigQuery external tables sit on top of the files, so there is no load job to run.
4. **Make one view.** `focus_unified` puts AWS, Azure and Google Cloud in the same columns, following the FOCUS cost schema.
5. **Serve a dashboard.** A small Flask service on Cloud Run reads the view and shows a graph, a table, and a chat box powered by Gemini.
6. **Put a sign-in in front of it.** A global load balancer with Identity-Aware Proxy lets in only named Google accounts.
7. **Watch it.** A daily check emails when a cloud's cost jumps, and another alert fires on server errors.
8. **Build it all as code.** Terraform builds the infrastructure, and GitHub Actions tests and deploys the app with no stored cloud keys.

---

## 🏆 Results

| | As of 1 January 2027 |
|---|---|
| **Address** | `https://finops.gcpcloudhub.in`, behind Google sign-in |
| **Clouds in one view** | 3: Amazon Web Services, Microsoft Azure, Google Cloud Platform |
| **Data delay** | About one day for AWS and Azure, 1 to 2 days for the first Google Cloud rows |
| **Stored cloud keys** | None. GitHub signs in with short-lived tokens |
| **Automatic tests** | 73, run before every deploy |
| **Deploy** | Push to `main`. The tests run first and the deploy follows if they pass |
| **Spend shown (30 days)** | AWS $5, Azure $12, Google Cloud waiting for its first export rows |

The dashboard shows where the money goes and how fresh each cloud's data is:

![Dashboard showing Amazon Web Services with its services and a daily spend chart](docs/snapshots/gcp/dashboard-amazon-web-services.png)

---

## 🧭 Architecture

The diagram at the top shows the full picture. This is the same flow in short:

```mermaid
flowchart LR
  subgraph aws [AWS]
    cur[Cost report<br/>legacy CUR] --> s3[(S3 bucket)]
  end
  subgraph az [Azure]
    exp[Cost export<br/>FOCUS format] --> sa[(Storage account)]
  end
  subgraph gcp [Google Cloud]
    sts[Storage Transfer<br/>daily] --> gcs[(Cloud Storage<br/>raw bucket)]
    gcs --> bq[(BigQuery<br/>focus_unified)]
    bill[Cloud Billing export] --> bq
    bq --> run[Cloud Run<br/>dashboard and API]
    run --> gem[Gemini on Vertex AI]
    lb[Load balancer + IAP] --> run
    sch[Cloud Scheduler] --> run
    run -.-> mon[Cloud Monitoring<br/>email alerts]
  end
  s3 --> sts
  sa --> sts
  user([You]) --> lb
```

### How the data arrives

| Source | What is written | How it reaches BigQuery | Delay |
|---|---|---|---|
| **AWS** | Legacy Cost and Usage Report files in S3, written up to 3 times a day | Storage Transfer copies to the raw bucket once a day, then the `aws_raw` external table reads it | About 1 day |
| **Azure** | FOCUS cost export files, written daily | Storage Transfer copies once a day, then the `azure_raw` external table reads it | 1 to 2 days |
| **Google Cloud** | Detailed billing export | Written straight into a BigQuery table | First rows 1 to 2 days after switching on |

### 🧮 The Common Cost View

`focus_unified` is a BigQuery view over the three sources. Every row has the same columns, whatever the cloud:

| Column | Meaning |
|---|---|
| `provider` | `aws`, `azure` or `gcp` |
| `service_name` | The cloud's own service name |
| `resource_name` | The resource, for example an instance ID |
| `env`, `owner` | From the resource tags, or `untagged` |
| `usage_date` | The day of the charge |
| `billed_cost` | The cost in US dollars, before credits |

### Access path

The Cloud Run service accepts traffic only from the load balancer (`internal-and-cloud-load-balancing`) and needs IAM authentication. Google sign-in (IAP) sits on the load balancer, so a person never reaches the service directly.

---

## 🧰 Tools and Technology

| Area | Tool | Purpose in this project |
|---|---|---|
| **Data** | **BigQuery** | Dataset `multihub_finops` with external tables, the billing export table, the `focus_unified` view and the `budgets` table |
| **Data** | **Cloud Storage** | Raw bucket that holds the copied AWS and Azure files |
| **Data** | **Storage Transfer Service** | Daily copy from S3 and from the Azure storage account into the raw bucket |
| **Compute** | **Cloud Run** | Runs the dashboard, the API and the Ask box |
| **AI** | **Vertex AI, Gemini** | Answers cost questions through a fixed list of read-only tools |
| **Access** | **Global load balancer, Identity-Aware Proxy** | Own address, managed certificate and Google sign-in |
| **Secrets** | **Secret Manager** | The Azure access token used by the transfer job |
| **Alerts** | **Cloud Scheduler, Cloud Monitoring** | Daily cost check and email alerts |
| **Images** | **Artifact Registry** | Container images of the app |
| **AWS side** | **Cost and Usage Report, S3** | Where AWS writes its daily cost files |
| **Azure side** | **Cost Management export, Storage account** | Where Azure writes its daily cost files |
| **Code** | **Python 3.12, Flask, gunicorn** | The API |
| **Code** | **google-genai, google-cloud-bigquery** | Gemini and BigQuery clients |
| **Page** | **One HTML page, IBM Plex fonts** | The dashboard, with no external requests |
| **Infra as code** | **Terraform** | Service accounts, keyless sign-in, load balancer, bucket, dataset, alerts |
| **CI/CD** | **GitHub Actions, Workload Identity Federation** | Tests, deploy and a read-only plan, with no stored keys |
| **Quality** | **pytest, pip-audit, Trivy, CodeQL, Dependabot** | Tests, known-weakness scans and weekly update pull requests |

---

## 🧱 What Was Built

### Terraform (`infra/gcp`)

| File | What it creates |
|---|---|
| [`main.tf`](infra/gcp/main.tf) | APIs, four service accounts (API, transfer, deploy, plan) and their roles |
| [`data.tf`](infra/gcp/data.tf) | The raw bucket, the BigQuery dataset and the image repository |
| [`wif.tf`](infra/gcp/wif.tf) | Keyless sign-in for GitHub Actions (Workload Identity Federation) |
| [`lb.tf`](infra/gcp/lb.tf) | Load balancer, managed certificate and Identity-Aware Proxy |
| [`monitoring.tf`](infra/gcp/monitoring.tf) | The scheduler service account, the Cloud Scheduler job, the email channel and three alert policies |
| [`variables.tf`](infra/gcp/variables.tf), [`outputs.tf`](infra/gcp/outputs.tf), [`versions.tf`](infra/gcp/versions.tf) | Inputs, outputs, provider and state settings |

### The application (`app`)

| Part | What it does |
|---|---|
| [`app/web/index.html`](app/web/index.html) and [`design.css`](app/web/design.css) | The dashboard page |
| [`app/api/main.py`](app/api/main.py) | Serves the page, `/api/costs`, `/api/ask` and `/internal/cost-alert`, and sets the security headers |
| [`app/api/agent.py`](app/api/agent.py) | The Gemini cost agent and its nine read-only tools |
| [`app/api/alert.py`](app/api/alert.py) | The rule for the daily cost-jump check |
| [`app/tests`](app/tests) | 73 automatic tests |
| [`app/Dockerfile`](app/Dockerfile) | The container for Cloud Run |

### Left out of Terraform on purpose

- **The Cloud Run service.** GitHub Actions deploys it, so Terraform never fights the pipeline.
- **The `finops` DNS record.** The DNS zone belongs to another project, so the record is added by hand.
- **The AWS and Azure sides, the transfer jobs, the external tables and the view.** These are console steps and SQL.

---

## 🚦 The Build Order

- [x] **Project and billing export:** a dedicated Google Cloud project, budget, and the detailed billing export to BigQuery
- [x] **AWS side:** the legacy Cost and Usage Report into an S3 bucket
- [x] **Azure side:** the FOCUS cost export into a storage account
- [x] **Copy to Google Cloud:** Storage Transfer Service, one daily job for each cloud
- [x] **One view:** external tables and `focus_unified` in BigQuery
- [x] **Dashboard:** the page, the API and Cloud Run
- [x] **Ask box:** the Gemini agent with fixed read-only tools
- [x] **Own address and sign-in:** load balancer, managed certificate and IAP
- [x] **Infrastructure as code:** Terraform and keyless GitHub Actions
- [x] **Demo resources:** a few small resources in each cloud, so real bills appear
- [x] **Alerts, tests and scanning:** daily cost check, error alerts, 73 tests, security scans
- [x] **Freshness, budgets and tag coverage:** per-cloud data dates, real budgets from BigQuery, and a tag coverage view
- [ ] **Teardown:** remove the load balancer, demo resources and bucket when the project ends (see [Clean Up](#-clean-up))

| Step | How it was checked |
|---|---|
| **Transfer** | The raw bucket holds files from both clouds after the daily run |
| **View** | `focus_unified` returns AWS and Azure rows with the same columns |
| **Dashboard** | Opens at the own address after Google sign-in, and is refused without it |
| **Deploy** | The latest `gcp-app-deploy` run on `main` is green, test job first, deploy job second |
| **Daily check** | A forced Scheduler run returned status 200 |

---

## 🖥 The Dashboard

One page, served by the Flask app. It has no external requests: the fonts are included in the repository.

| Part | What it shows |
|---|---|
| **Graph view** | All clouds at the left, one cloud's services at the right. Click a cloud, then a service, then a resource |
| **Table view** | The same data as rows, with a **CSV export** |
| **Cloud cards** | Cost for the chosen period, the date the data runs to (or "Waiting for data"), and a budget bar that appears only when a budget is set |
| **Side panel** | Tabs for **Overview, Services, Resources, Anomalies, Savings** and **Tags** |
| **Tags tab** | Tag coverage, the share of spend on resources that have both `env` and `owner`, and the largest untagged resources |
| **Services with no cost** | Services under one cent are grouped into one "Other" box |
| **Filters** | Date range, environment, and a background choice |

### Budgets

Budgets come from a small BigQuery table, so there are no numbers hard-coded in the page. A cloud with no row shows no budget bar.

```sql
CREATE TABLE IF NOT EXISTS `multicloud-finops.multihub_finops.budgets` (provider STRING, monthly_usd FLOAT64);
INSERT INTO `multicloud-finops.multihub_finops.budgets` (provider, monthly_usd) VALUES ('aws', 10), ('azure', 20), ('gcp', 60)
```

### The Ask box

A chat box that answers cost questions with Gemini, for example "What will my cost be at the end of this month?" or "What can I turn off?". It cannot browse or run free-form queries. It can only call nine fixed, read-only tools:

| Tool group | Answers |
|---|---|
| **Totals and ranking** | Spend by cloud, top services, top resources |
| **Trend and comparison** | Daily trend, this period against the one before |
| **Tags** | Resources with no owner, tag coverage |
| **Forecast and savings** | Simple month-end projection, resources that could be switched off (a person checks each one first) |

---

## 🔔 Alerts

Cloud Scheduler calls `/internal/cost-alert` every day at 09:00 India time, with its own service account. It compares the last 3 full days with the 7 days before.

- **Cost jump:** an email goes out if a cloud's daily cost rose by **50%** and by at least **$1 a day**. A cloud with no earlier spend is skipped.
- **Server errors:** an email goes out on more than 4 server errors in 5 minutes.
- **Failed check:** an email goes out if the daily check itself fails.

All of it is in [`monitoring.tf`](infra/gcp/monitoring.tf). The address is set in the git-ignored `infra/gcp/terraform.tfvars`. There is no outside uptime check, because the site sits behind a sign-in.

---

## 🔁 CI/CD: Keyless

GitHub Actions signs in to Google Cloud with a short-lived token that GitHub issues for this repository only. No cloud key is stored anywhere.

```mermaid
flowchart LR
    PR["Pull request"] --> T["Tests"]
    PR --> P["Terraform plan<br/>(read-only identity)"]
    M["Push to main"] --> T2["Tests"]
    T2 -->|pass| D["Build image and deploy<br/>(deploy identity)"]
    D --> R["Cloud Run"]
    T --> O["GitHub OIDC token"]
    P --> O
    D --> O
    O --> W["Workload Identity Federation<br/>on Google Cloud"]
```

| Workflow | When it runs | What it does |
|---|---|---|
| [`deploy.yml`](.github/workflows/deploy.yml) | Pull requests and pushes that change `app/` | Tests first. The deploy job runs only on `main`, after the tests pass |
| [`terraform-plan.yml`](.github/workflows/terraform-plan.yml) | Pull requests that change `infra/gcp/` | A read-only plan, so a change is visible before it is applied |
| [`codeql.yml`](.github/workflows/codeql.yml) | Pushes, pull requests and weekly | Code scanning of the Python code (free on public repositories, skipped on private ones) |
| [`dependabot.yml`](.github/dependabot.yml) | Weekly | Update pull requests for Python packages, Docker, GitHub Actions and Terraform |

`terraform apply` is never run by the pipeline. A person runs it, after reading the plan.

---

## 🔐 Security

- **Google sign-in in front of everything.** Identity-Aware Proxy sits on the load balancer, and only named accounts are allowed.
- **No direct path to the service.** Cloud Run takes traffic only from the load balancer and needs IAM authentication.
- **No stored cloud keys.** Keyless GitHub sign-in on Google Cloud, with separate identities for plan (read-only) and deploy.
- **Separate service accounts** for the API, the transfer job, the deploy, the plan and the scheduler, each with only the roles it needs. The scheduler can call one service and nothing else.
- **Secrets stay out of the repository.** The Azure access token is in Secret Manager. State, key files and the alert address are git-ignored.
- **The Ask box is boxed in.** Nine fixed read-only tools, questions up to 300 characters, 12 questions a minute, same-origin JSON only. Resource names from the clouds are treated as untrusted text: control characters are removed, names are cut to 80 characters, and answers are shown as plain text, never as HTML.
- **Security headers** on every response, including a Content-Security-Policy. The page loads nothing from outside.
- **Scanning.** CodeQL, Trivy on the image and `pip-audit` on the packages report findings without blocking the deploy. Dependabot opens weekly update pull requests.
- **Not the AWS management account.** The AWS side uses a member account.

---

## 💰 Cost

These are estimates, before tax.

| What | Rough cost |
|---|---|
| **Global load balancer** | About ₹60 to 70 a day. This is the only item that costs every day |
| **Cloud Run** | Close to nothing at this traffic, because it scales to zero |
| **BigQuery, Cloud Storage, Transfer, Scheduler, Monitoring** | Cents a month at this size |
| **Demo resources in the three clouds** | Small. They exist only so real bills appear |

A billing budget of ₹1000 guards the project. The load balancer is also the first thing removed in the [clean up](#-clean-up).

---

## 🚧 Known Limits

- **AWS rows show as `untagged`.** AWS activates cost allocation tags only from the management account, and this project uses a member account on purpose.
- **Data is a day or two behind.** Each cloud writes its files on its own schedule, and the transfer runs once a day.
- **Google Cloud rows start late.** The first rows of the billing export arrive 1 to 2 days after it is switched on, so the card says "Waiting for data" until then.
- **The billing export covers the whole billing account.** The view does not yet filter by project, so a hub running-cost line is not shown.
- **Only named accounts can open the dashboard.** Adding a viewer is a Terraform change.

---

## 🚀 Reproduce It

**You need:** a Google Cloud project with billing, an AWS member account, an Azure subscription, a domain you control, and a copy of this repository on GitHub. Change the project ID, the domain and the repository name in the Terraform variables and in the workflow files.

**1. One-time setup on Google Cloud**

Create the state bucket, then build the infrastructure. The full steps, including the GitHub variables, are in [`infra/gcp/README.md`](infra/gcp/README.md).

```text
gcloud auth login
gcloud auth application-default login
gcloud storage buckets create gs://<your-state-bucket> --project=<project> --location=asia-south1 --uniform-bucket-level-access --public-access-prevention
cd infra/gcp
terraform init -backend-config="bucket=<your-state-bucket>" -backend-config="prefix=gcp"
terraform plan -out tfplan
terraform apply tfplan
```

**2. Switch on the three cost sources**

| Cloud | What to switch on |
|---|---|
| **AWS** | A legacy Cost and Usage Report with daily detail, written to an S3 bucket |
| **Azure** | A FOCUS cost export, daily, written to a storage account |
| **Google Cloud** | Billing export, detailed usage cost, into the `multihub_finops` dataset |

These are console steps, so they are described here and not scripted.

**3. Copy and read the files**

- Create one **Storage Transfer Service** job for each cloud, running once a day, into the raw bucket. For Azure, keep the access token in Secret Manager.
- In BigQuery, create the external tables `aws_raw` and `azure_raw` over the raw bucket, then the view `focus_unified`.
- Create the `budgets` table with the SQL in [The Dashboard](#budgets).

**4. Deploy**

Set the GitHub repository variables listed in the infra README, then push to `main`. The tests run and the deploy follows. Add the DNS record for the dashboard address by hand.

---

## 🧹 Clean Up

Terraform deletes only what it built. The transfer jobs, the external tables and the demo resources are removed by hand, so the order matters:

1. Remove the load balancer parts first (`terraform destroy -target=...` on the resources in `lb.tf`). This is the only part that costs money every day.
2. Delete the `finops` DNS record by hand.
3. Delete the two Storage Transfer jobs.
4. Delete the demo resources in AWS, Azure and Google Cloud.
5. Remove the AWS report and S3 bucket, and the Azure export and storage account.
6. Run a full `terraform destroy` for the alerts and the rest. The bucket and dataset are protected by `prevent_destroy` on purpose, so remove that line in code when you mean it.
7. List what is left in all three clouds, then unlink billing or delete the project.

---

## 📖 Glossary

| Term | Meaning |
|---|---|
| **FinOps** | Managing cloud cost so that spend is visible, owned and under control |
| **FOCUS** | An open cost schema that gives every cloud's bill the same column names |
| **CUR** | AWS Cost and Usage Report, the detailed billing file AWS writes to S3 |
| **Storage Transfer Service** | A Google service that copies data between clouds on a schedule |
| **External table** | A BigQuery table that reads files in a bucket, without loading them |
| **View** | A saved query that looks like a table |
| **Cloud Run** | Google's service for running a container without managing servers |
| **IAP, Identity-Aware Proxy** | Google sign-in placed in front of an application |
| **Serverless NEG** | The link that lets a load balancer send traffic to Cloud Run |
| **Workload Identity Federation** | Google Cloud trusts a short-lived token instead of a stored key |
| **Tag coverage** | The share of spend on resources that have both an owner and an environment tag |
| **Anomaly** | A cost that rose sharply against the week before |

---

## 📸 Screenshots

| Folder | What it shows |
|---|---|
| [`docs/snapshots/gcp/`](docs/snapshots/gcp/) | The dashboard, and the Google Cloud console steps |
| [`docs/snapshots/aws/`](docs/snapshots/aws/) | The AWS cost report and S3 bucket |
| [`docs/snapshots/azure/`](docs/snapshots/azure/) | The Azure cost export and storage account |

<details>
<summary><b>🖥 Dashboard views</b></summary>

**Microsoft Azure: services, budget used and analysis**

![Microsoft Azure view](docs/snapshots/gcp/dashboard-microsoft-azure.png)

**Google Cloud Platform: waiting for its first billing rows**

![Google Cloud Platform view](docs/snapshots/gcp/dashboard-google-cloud-waiting.png)

</details>

---

## 📁 Repository Layout

```text
.
├── README.md                          # this page
├── .github/
│   ├── workflows/
│   │   ├── deploy.yml                 # tests, then build and deploy to Cloud Run
│   │   ├── terraform-plan.yml         # read-only plan on pull requests
│   │   └── codeql.yml                 # code scanning
│   └── dependabot.yml                 # weekly update pull requests
├── app/
│   ├── Dockerfile                     # container for Cloud Run
│   ├── requirements-dev.txt           # test and audit tools
│   ├── api/
│   │   ├── main.py                    # page, /api/costs, /api/ask, /internal/cost-alert
│   │   ├── agent.py                   # Gemini agent and its nine tools
│   │   ├── alert.py                   # daily cost-jump rule
│   │   └── requirements.txt           # Flask, gunicorn, BigQuery and Gemini clients
│   ├── web/
│   │   ├── index.html                 # the dashboard
│   │   ├── design.css                 # its styles
│   │   ├── assets/logos/              # AWS, Azure and Google Cloud marks
│   │   └── fonts/                     # IBM Plex, self-hosted
│   └── tests/                         # 73 automatic tests
├── infra/
│   ├── gcp/                           # Terraform for the hub (see its README)
│   ├── aws/                           # reserved for the AWS side
│   └── azure/                         # reserved for the Azure side
└── docs/
    ├── images/                        # architecture diagram (PNG and SVG)
    └── snapshots/                     # screenshots per cloud
```

---

<div align="center">

**Maintained by [Bikram Singh](https://github.com/bikram-singh)** · GCP Infrastructure and DevOps Lead

*BigQuery · Storage Transfer · Cloud Run · Gemini · IAP · Terraform · GitHub Actions · Workload Identity Federation*

</div>
