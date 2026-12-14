#!/usr/bin/env bash
set -euo pipefail

REPLICAS="${1:-2}"

echo "==> Step 1: Restoring Cats vs Dogs deployment to ${REPLICAS} replicas..."
kubectl scale deployment/cats-vs-dogs --replicas="${REPLICAS}"
kubectl rollout status deployment/cats-vs-dogs --timeout=120s
kubectl get pods -l app=cats-vs-dogs

echo ""
echo "==> Step 2: Verifying application recovery..."
curl -sf http://localhost:30080/health
echo ""

echo "==> Step 3: Waiting 25s for Prometheus & Alertmanager to resolve the alert..."
sleep 25

echo "==> Step 4: Checking Prometheus active alerts:"
curl -sf http://localhost:30090/api/v1/alerts | python3 -m json.tool || true

echo ""
echo "==> Step 5: Checking recent webhook receiver logs for resolved notification:"
kubectl logs -n monitoring deploy/alert-webhook --tail=25 || true
