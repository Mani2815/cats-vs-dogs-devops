#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${APP_URL:-http://localhost:30080}"

echo "==> Kubernetes Resources:"
kubectl get deployments,pods,svc -l app=cats-vs-dogs
kubectl get jobs,cronjobs -l app=cats-vs-dogs || true

echo ""
echo "==> Verifying /health:"
curl -sf "${BASE_URL}/health"
echo ""

echo "==> Verifying /ready:"
curl -sf "${BASE_URL}/ready"
echo ""

echo "==> Verifying /version:"
curl -sf "${BASE_URL}/version"
echo ""

echo "==> Verifying /results:"
curl -sf "${BASE_URL}/results"
echo ""

echo "==> Verifying /metrics (first 15 lines of app metrics):"
curl -sf "${BASE_URL}/metrics" | grep -E "^(http_requests_total|votes_total|app_up|app_process_)" | head -n 15

echo ""
echo "==> All checks passed!"
