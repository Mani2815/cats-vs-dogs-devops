# Cats vs Dogs – DevOps End-to-End Application

A lightweight, production-inspired **Cats vs Dogs** voting web application developed for **CHRIST (Deemed to be University), MCA V Trimester, Course MCA523-5 (DevOps End Trimester Examination)**.

It demonstrates end-to-end DevOps practices across **Q1(a) Kubernetes Deployment**, **Q1(b) Advanced Kubernetes & Helm**, **Q2(a) Automated CI/CD with GitHub Actions & Self-Hosted Runner**, and **Q2(b) Prometheus, Alertmanager & Grafana Monitoring**.

---

## Architecture Diagram

```mermaid
flowchart LR
    Dev["Developer Push to main"] --> GHA["GitHub Actions CI (ubuntu-latest)"]
    GHA --> Pytest["Pytest Unit Tests"]
    Pytest --> DockerBuild["Docker Build + Smoke Test"]
    DockerBuild --> Hub["Docker Hub Registry"]
    Hub --> Runner["Self-Hosted Runner (macOS)"]
    Runner -->|Helm / kubectl| K8S["Docker Desktop Kubernetes"]

    subgraph K8S["Docker Desktop Kubernetes"]
        SVC["Service: cats-vs-dogs (NodePort 30080)"] --> PODS["Deployment: cats-vs-dogs (v1/v2, 2-4 Pods)"]
        CM["ConfigMap + Secret"] --> PODS
        JOB["Job & CronJob (* * * * *)"] --> SVC
        BB["Blackbox Exporter (:9115)"] -->|HTTP /health probe| SVC
        PROM["Prometheus (:30090)"] -->|Scrape /metrics| PODS
        PROM -->|Probe target| BB
        PROM -->|Fire alerts| AM["Alertmanager (:30093)"]
        AM -->|Webhook| WH["Local Webhook Receiver (:8080)"]
        GRAF["Grafana (:30030)"] -->|PromQL| PROM
    end

    User["User Browser / curl"] --> SVC
```

---

## Prerequisites

- **macOS** (Apple Silicon or Intel) with **Docker Desktop** (Kubernetes enabled in Settings → Kubernetes)
- **Python 3.11+** (`python3`, `pip`)
- **kubectl** (bundled with Docker Desktop)
- **Helm 3** (`brew install helm`)
- **Git & GitHub account** (with repository secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`)
- **Docker Hub account**

Verify local prerequisites:

```bash
docker version
kubectl cluster-info
helm version
python3 --version
```

---

## Local Application Execution

```bash
cd cats-vs-dogs-devops
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Run automated tests
pytest -v

# Run locally with Flask
python app.py

# Or run locally with Gunicorn (production WSGI server)
gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 4 app:app
```

Open `http://localhost:5000` in your browser.

---

## Docker Build and Push Commands

Build `v1` and `v2` images locally and optionally push to Docker Hub:

```bash
# Build v1 (local & Docker Hub tag)
docker build --build-arg APP_VERSION=v1 -t cats-vs-dogs:v1 .
docker build --build-arg APP_VERSION=v1 -t <DOCKERHUB_USERNAME>/cats-vs-dogs:v1 .

# Build v2 for rolling update demonstration
docker build --build-arg APP_VERSION=v2 -t cats-vs-dogs:v2 .
docker build --build-arg APP_VERSION=v2 -t <DOCKERHUB_USERNAME>/cats-vs-dogs:v2 .

# Smoke test locally
docker run -d --name cats-smoke -p 5000:5000 cats-vs-dogs:v1
curl -sf http://localhost:5000/health
docker rm -f cats-smoke

# Push to Docker Hub
docker login
docker push <DOCKERHUB_USERNAME>/cats-vs-dogs:v1
docker push <DOCKERHUB_USERNAME>/cats-vs-dogs:v2
```

---

## Kubernetes Deployment Commands (Q1a)

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

kubectl rollout status deployment/cats-vs-dogs
kubectl get deployments,pods,svc -l app=cats-vs-dogs
```

Access the application at `http://localhost:30080`.

---

## Scaling Commands

```bash
# Scale from 2 to 4 replicas
kubectl scale deployment/cats-vs-dogs --replicas=4
kubectl get pods -l app=cats-vs-dogs -w

# Test load balancing across Pod hostnames
for i in {1..6}; do curl -s http://localhost:30080/version | grep -o '"hostname":"[^"]*"'; done
```

---

## Rolling Update Commands (v1 → v2)

```bash
# Ensure v2 image is built
docker build --build-arg APP_VERSION=v2 -t cats-vs-dogs:v2 .

# Trigger RollingUpdate (maxUnavailable: 0, maxSurge: 1)
kubectl set image deployment/cats-vs-dogs cats-vs-dogs=cats-vs-dogs:v2
kubectl rollout status deployment/cats-vs-dogs
kubectl rollout history deployment/cats-vs-dogs

# Verify updated version
curl -sf http://localhost:30080/version
```

---

## ConfigMap and Secret Configuration (Q1b)

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml

# Restart pods so they load updated ConfigMap/Secret env vars
kubectl rollout restart deployment/cats-vs-dogs
kubectl rollout status deployment/cats-vs-dogs

# Inspect ConfigMap and Secret metadata (never expose secret values in logs/UI)
kubectl describe configmap cats-vs-dogs-config
kubectl describe secret cats-vs-dogs-secret
```

---

## Job and CronJob Commands (Q1b)

```bash
# Run one-time validation Job
kubectl apply -f k8s/job.yaml
kubectl get jobs
kubectl wait --for=condition=complete job/cats-vs-dogs-config-check --timeout=60s
kubectl logs job/cats-vs-dogs-config-check

# Create scheduled CronJob (* * * * *)
kubectl apply -f k8s/cronjob.yaml
kubectl get cronjobs
# Wait ~60 seconds and inspect triggered Jobs and logs
kubectl get jobs -l task=maintenance --watch
kubectl logs -l task=maintenance --tail=30
```

---

## Helm Installation, Upgrade, and Migration (Q1b)

### Migrating from Manual Manifests to Helm

**Option A: Clean Cutover (recommended for exam simplicity)**

```bash
kubectl delete -f k8s/
helm install cats-vs-dogs ./helm/cats-vs-dogs
```

**Option B: In-Place Resource Adoption (zero conflict)**

```bash
for kind in deployment service configmap secret; do
  kubectl label $kind cats-vs-dogs* app.kubernetes.io/managed-by=Helm --overwrite || true
  kubectl annotate $kind cats-vs-dogs* meta.helm.sh/release-name=cats-vs-dogs meta.helm.sh/release-namespace=default --overwrite || true
done
```
*(Or adopt each exact resource name: `deployment/cats-vs-dogs`, `service/cats-vs-dogs`, `configmap/cats-vs-dogs-config`, `secret/cats-vs-dogs-secret`, `cronjob/cats-vs-dogs-maintenance`, then delete the manual Job `cats-vs-dogs-config-check` and run `helm upgrade --install cats-vs-dogs ./helm/cats-vs-dogs`.)*

### Helm Lifecycle Commands

```bash
# Lint and render templates
helm lint ./helm/cats-vs-dogs
helm template cats-vs-dogs ./helm/cats-vs-dogs

# Install release
helm install cats-vs-dogs ./helm/cats-vs-dogs

# Inspect releases and history
helm list
helm status cats-vs-dogs
helm history cats-vs-dogs

# Upgrade configuration (change theme and environment)
helm upgrade cats-vs-dogs ./helm/cats-vs-dogs \
  --reuse-values \
  --set config.appTheme=dark \
  --set config.appEnv=staging

# Verify updated UI theme & environment
curl -sf http://localhost:30080/version

# Rollback to revision 1
helm rollback cats-vs-dogs 1
helm history cats-vs-dogs
```

---

## GitHub Actions & Self-Hosted Runner Setup (Q2a)

### 1. Configure GitHub Secrets

In your GitHub repository: **Settings → Secrets and variables → Actions → New repository secret**:
- `DOCKERHUB_USERNAME`: Your Docker Hub username
- `DOCKERHUB_TOKEN`: A Docker Hub Personal Access Token (Read/Write)

### 2. Configure macOS Self-Hosted Runner

In your GitHub repository: **Settings → Actions → Runners → New self-hosted runner → macOS (ARM64/x64)**:

```bash
mkdir -p ~/actions-runner && cd ~/actions-runner
# Download and extract the exact runner archive shown in GitHub UI
# curl -o actions-runner-osx-arm64-<version>.tar.gz -L <url>
# tar xzf ./actions-runner-osx-arm64-<version>.tar.gz

# Configure runner (uses current user PATH including kubectl, helm, docker)
./config.sh --url https://github.com/<OWNER>/<REPO> --token <REGISTRATION_TOKEN>

# Run interactively during exam OR install as macOS LaunchAgent
./run.sh
# Optional background service:
# ./svc.sh install && ./svc.sh start
```

### 3. Security Notes for Self-Hosted Runners

- The workflow in [.github/workflows/cicd.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/.github/workflows/cicd.yaml) triggers only on `push` to `main` (and `workflow_dispatch`), and the `deploy` job explicitly enforces `if: github.ref == 'refs/heads/main'`.
- Never attach a self-hosted runner to a public repository accepting untrusted fork PRs.

---

## Monitoring & Grafana Setup (Q2b)

### Deploy Lightweight Monitoring Stack

```bash
kubectl apply -f monitoring/prometheus.yaml
kubectl apply -f monitoring/alert-rules.yaml
kubectl apply -f monitoring/blackbox.yaml
kubectl apply -f monitoring/alertmanager.yaml
kubectl create configmap grafana-dashboard \
  --from-file=cats-vs-dogs.json=monitoring/grafana-dashboard.json \
  -n monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f monitoring/grafana.yaml

kubectl get pods,svc -n monitoring
```

| Component | URL | Credentials |
| --- | --- | --- |
| Cats vs Dogs App | `http://localhost:30080` | None |
| Prometheus | `http://localhost:30090` | None |
| Alertmanager | `http://localhost:30093` | None |
| Grafana | `http://localhost:30030` | `admin` / `admin` |

*(Optional alternative: Helm install using `helm install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace -f monitoring/monitoring-values.yaml`.)*

### Grafana Dashboard Configuration

Grafana automatically provisions the **Prometheus** data source (`http://prometheus.monitoring.svc.cluster.local:9090`) and imports [grafana-dashboard.json](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/grafana-dashboard.json). You can also import `monitoring/grafana-dashboard.json` manually via **Dashboards → Import → Upload JSON**.

---

## Failure Simulation (Q2b)

```bash
# Run automated simulation script OR execute manually:
./scripts/simulate-failure.sh

# Manual step-by-step:
kubectl scale deployment/cats-vs-dogs --replicas=0
curl -i --max-time 3 http://localhost:30080/health
# Wait ~25s for Blackbox probe & Prometheus alert rule (for: 15s)
curl -s http://localhost:30090/api/v1/alerts | python3 -m json.tool
curl -s http://localhost:30093/api/v2/alerts | python3 -m json.tool
kubectl logs -n monitoring deploy/alert-webhook --tail=30

# Restore application and verify alert resolution:
./scripts/restore.sh 2
```

---

## Troubleshooting Commands

```bash
kubectl get events --sort-by=.lastTimestamp
kubectl describe pod <pod-name>
kubectl logs -l app=cats-vs-dogs --tail=50
kubectl logs -n monitoring deploy/prometheus --tail=50
kubectl logs -n monitoring deploy/alertmanager --tail=50
kubectl logs -n monitoring deploy/blackbox-exporter --tail=50
```

---

## Cleanup Commands

```bash
# Remove Helm release (or manual manifests)
helm uninstall cats-vs-dogs || kubectl delete -f k8s/ --ignore-not-found

# Remove monitoring namespace and ClusterRole/ClusterRoleBinding
kubectl delete namespace monitoring --ignore-not-found
kubectl delete clusterrole prometheus-monitoring --ignore-not-found
kubectl delete clusterrolebinding prometheus-monitoring --ignore-not-found
```
