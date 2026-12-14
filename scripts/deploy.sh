#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="k8s"
WITH_MONITORING=false

for arg in "$@"; do
  case "$arg" in
    --helm) MODE="helm" ;;
    --k8s) MODE="k8s" ;;
    --with-monitoring) WITH_MONITORING=true ;;
    *)
      echo "Unknown option: $arg"
      echo "Usage: $0 [--k8s|--helm] [--with-monitoring]"
      exit 1
      ;;
  esac
done

echo "==> Building Docker image cats-vs-dogs:v1..."
docker build --build-arg APP_VERSION=v1 -t cats-vs-dogs:v1 "${ROOT_DIR}"

if [[ "${MODE}" == "helm" ]]; then
  echo "==> Deploying Cats vs Dogs via Helm..."
  helm upgrade --install cats-vs-dogs "${ROOT_DIR}/helm/cats-vs-dogs"
else
  echo "==> Deploying Cats vs Dogs via Kubernetes manifests..."
  kubectl apply -f "${ROOT_DIR}/k8s/configmap.yaml"
  kubectl apply -f "${ROOT_DIR}/k8s/secret.yaml"
  kubectl apply -f "${ROOT_DIR}/k8s/deployment.yaml"
  kubectl apply -f "${ROOT_DIR}/k8s/service.yaml"
  kubectl apply -f "${ROOT_DIR}/k8s/job.yaml"
  kubectl apply -f "${ROOT_DIR}/k8s/cronjob.yaml"
fi

echo "==> Waiting for deployment rollout..."
kubectl rollout status deployment/cats-vs-dogs --timeout=120s

if [[ "${WITH_MONITORING}" == "true" ]]; then
  echo "==> Deploying Monitoring Stack (Prometheus, Blackbox, Alertmanager, Grafana)..."
  kubectl apply -f "${ROOT_DIR}/monitoring/prometheus.yaml"
  kubectl apply -f "${ROOT_DIR}/monitoring/alert-rules.yaml"
  kubectl apply -f "${ROOT_DIR}/monitoring/blackbox.yaml"
  kubectl apply -f "${ROOT_DIR}/monitoring/alertmanager.yaml"
  kubectl create configmap grafana-dashboard \
    --from-file=cats-vs-dogs.json="${ROOT_DIR}/monitoring/grafana-dashboard.json" \
    -n monitoring --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -f "${ROOT_DIR}/monitoring/grafana.yaml"

  kubectl rollout status deployment/prometheus -n monitoring --timeout=120s
  kubectl rollout status deployment/alertmanager -n monitoring --timeout=120s
  kubectl rollout status deployment/grafana -n monitoring --timeout=120s
fi

echo "==> Deployment complete! App URL: http://localhost:30080"
