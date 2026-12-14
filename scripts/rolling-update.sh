#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_NAME="${1:-cats-vs-dogs:v2}"

echo "==> Building v2 Docker image (${IMAGE_NAME})..."
docker build --build-arg APP_VERSION=v2 -t "${IMAGE_NAME}" "${ROOT_DIR}"

if command -v helm >/dev/null 2>&1 && helm status cats-vs-dogs >/dev/null 2>&1; then
  echo "==> Detected Helm release; upgrading via Helm..."
  REPO="${IMAGE_NAME%:*}"
  TAG="${IMAGE_NAME##*:}"
  helm upgrade cats-vs-dogs "${ROOT_DIR}/helm/cats-vs-dogs" \
    --reuse-values \
    --set image.repository="${REPO}" \
    --set image.tag="${TAG}" \
    --set config.appVersion="${TAG}"
else
  echo "==> Updating Kubernetes Deployment image to ${IMAGE_NAME}..."
  kubectl set image deployment/cats-vs-dogs cats-vs-dogs="${IMAGE_NAME}"
  if kubectl get configmap cats-vs-dogs-config >/dev/null 2>&1; then
    kubectl patch configmap cats-vs-dogs-config \
      --type merge -p '{"data":{"APP_VERSION":"v2"}}'
    kubectl rollout restart deployment/cats-vs-dogs
  fi
fi

echo "==> Watching rolling update status..."
kubectl rollout status deployment/cats-vs-dogs --timeout=120s

echo "==> Rollout history:"
kubectl rollout history deployment/cats-vs-dogs

echo "==> Verifying updated version endpoint:"
curl -sf http://localhost:30080/version
echo ""
