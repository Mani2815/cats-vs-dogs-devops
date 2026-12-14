#!/usr/bin/env bash
set -euo pipefail

echo "==> Step 1: Scaling Cats vs Dogs deployment to 0 replicas..."
kubectl scale deployment/cats-vs-dogs --replicas=0
kubectl get pods -l app=cats-vs-dogs

echo ""
echo "==> Step 2: Verifying application unavailability on http://localhost:30080/health..."
if curl -sf --max-time 3 http://localhost:30080/health >/dev/null 2>&1; then
  echo "Application still reachable (pods terminating...); waiting 5s..."
  sleep 5
fi
curl -i --max-time 3 http://localhost:30080/health || echo "Confirmed: Application is unreachable!"

echo ""
echo "==> Step 3: Waiting 25s for Blackbox probe & Prometheus alert (for: 15s) to fire..."
sleep 25

echo "==> Step 4: Querying Prometheus alerts API (http://localhost:30090/api/v1/alerts)..."
curl -sf http://localhost:30090/api/v1/alerts | python3 -m json.tool || echo "Prometheus not reachable on localhost:30090"

echo ""
echo "==> Step 5: Querying Alertmanager API (http://localhost:30093/api/v2/alerts)..."
curl -sf http://localhost:30093/api/v2/alerts | python3 -m json.tool || echo "Alertmanager not reachable on localhost:30093"

echo ""
echo "==> Step 6: Recent local webhook receiver logs:"
kubectl logs -n monitoring deploy/alert-webhook --tail=30 || true
