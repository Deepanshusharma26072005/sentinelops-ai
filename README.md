# SentinelOps AI

A small cloud security and reliability platform that **monitors an application, restarts it when it fails, scans for security risks, and uses machine learning to explain unusual behaviour in plain language.** Built to learn and demonstrate DevOps, cloud (Azure) and security practices end to end.

## What it does
| Area | What is built |
|---|---|
| CI/CD | GitHub Actions: lint (ruff), tests (pytest), Docker build with a smoke test, and a security job (bandit, pip-audit) |
| Monitoring | Prometheus scrapes the app every 5 seconds; Grafana dashboard; alert rules for downtime and high error rate |
| Infrastructure as Code | Terraform builds the Azure network, a firewall that only allows my own IP, and a Linux VM |
| Self-healing | A healer container checks `/health` and restarts the app after 3 failed checks |
| Cloud security | A Python scanner reads Azure CLI output and flags risky firewall rules and unsafe storage settings |
| Supply-chain security | Pinned dependency versions, vulnerable libraries upgraded after `pip-audit` findings, GitHub Actions pinned to commit hashes |
| AI / ML | An anomaly detector (Isolation Forest plus a deviation check) watches live metrics and explains each alert in plain language |

## Architecture
```
Developer -> GitHub -> GitHub Actions (lint, test, Docker build + smoke test, security scans)

Terraform -> Azure: resource group, VNet, subnet, NSG (my IP only), Linux VM

Docker Compose (local or on the VM):
  FastAPI app (/health, /metrics) <- Prometheus (alert rules) <- Grafana (dashboard)
  Healer: checks /health, restarts the app container
  ML detector: reads metrics from Prometheus -> flags anomalies -> plain-language alert + log
```

## Tech stack
Python (FastAPI, scikit-learn), Docker, Docker Compose, GitHub Actions, Prometheus, Grafana, Terraform, Microsoft Azure, bandit, pip-audit

## Repository layout
```
app/        demo FastAPI app (health, metrics, demo endpoints)
healer/     self-healing service
scanner/    Azure misconfiguration scanner and sample data
ml/         metrics collector, model training, hybrid detector, live detector, explainer
scripts/    traffic generator (normal, burst, errors, slow)
infra/      Terraform for Azure
monitoring/ Prometheus config and alert rules
tests/      unit tests (app, scanner, explainer)
docs/       screenshots
```

## Run it locally
```bash
docker compose up -d --build
```
- App: http://localhost:8000/health
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (change the default password on first login)

Try the self-healing: `curl localhost:8000/break` makes the app unhealthy, and the healer restarts it within about 20 seconds. The `/break` endpoint is for demos only.

## AI anomaly detection
```bash
pip install -r requirements.txt -r requirements-dev.txt -r requirements-ml.txt
python scripts/traffic.py --mode normal --minutes 20      # generate normal traffic
python -m ml.collect --minutes 18 --out data/normal.csv   # save metrics from Prometheus
python -m ml.train                                        # train the model
python -m ml.try_model                                    # test on made-up situations
python -m ml.live                                         # watch live traffic
```
The model learns normal request rate, error ratio and average latency. An Isolation Forest finds unusual combinations, and a simple deviation check catches extreme values that a forest can miss (a lesson from testing). Each alert is explained in plain language and saved to `logs/alerts.jsonl`.

## Cloud security scanner
```bash
az network nsg list -o json > nsg.json
az storage account list -o json > storage.json
python -m scanner.misconfig_scanner --nsg nsg.json --storage storage.json
```

## Deploy to Azure
```bash
cd infra
export ARM_SUBSCRIPTION_ID=$(az account show --query id --output tsv)
export TF_VAR_my_ip="$(curl -s https://ifconfig.me)/32"
terraform init
terraform apply
```
Then SSH to the VM with the key, install Docker, clone this repo and run `docker compose up -d --build`. Remove everything with `terraform destroy`.

**Security and cost controls:** the firewall only allows my own IP; login uses an SSH key; the VM auto-shuts down at 11 PM; a monthly budget alert is set; resources are destroyed after each session.

## Screenshots
Grafana dashboard:

![Grafana dashboard](docs/screenshots/04-grafana-dashboard.png)

Alert firing when the app goes down:

![Alert firing](docs/screenshots/02-alert-firing.png)

Running on an Azure VM:

![Running on Azure](docs/screenshots/05-running-on-azure.png)

Self-healing logs:

![Self-healing logs](docs/screenshots/06-self-healing-logs.png)

Cloud misconfiguration scanner:

![Misconfiguration scanner](docs/screenshots/07-misconfig-scanner.png)

ML anomaly detector test:

![ML anomaly detector](docs/screenshots/09-ml-anomaly-detector.png)

Plain-language alert explanation:

![Alert explanation](docs/screenshots/11-alert-explanation.png)

## Limitations (honest notes)
- The model is trained on about 80 samples of **generated** traffic, which is fine for a demo. A real system needs weeks of real data.
- The detector can still raise false alarms. It only alerts after 3 consecutive unusual readings (4 for weak signals), which removed the ramp-up false alarm in my tests, but the thresholds are tuned on generated traffic only.
- It only watches three numbers: request rate, error ratio and latency.
- The healer uses the Docker socket, which gives it broad power over Docker. In production, an orchestrator such as Kubernetes does this with health probes.
- Setting up Docker and the app on the Azure VM is still manual. Automating it (cloud-init) is a planned improvement.
- Rolling back a faulty deployment automatically is not built yet.

## What I learned
Building and operating a full pipeline taught me more than any single tool: infrastructure as code, monitoring and alerting, supply-chain security (after the Trivy compromise, I pinned my actions and checked release dates), cost control on a student budget, and how to debug real problems step by step.

## Progress
- [x] Stage 1: Dockerized FastAPI app
- [x] Stage 2: CI pipeline
- [x] Stage 3: Monitoring and alerting
- [x] Stage 4: Terraform and Azure deployment
- [x] Stage 5: Self-healing
- [x] Stage 6: Security checks
- [x] Stage 7: ML anomaly detection and plain-language alerts
