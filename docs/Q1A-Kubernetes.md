# Question 1(a): Kubernetes Deployment, Scaling & Rolling Update

## Aim
Deploy the containerized **Cats vs Dogs** Flask application on Docker Desktop Kubernetes using a `Deployment` and `NodePort` `Service`, configure resource requests/limits and health probes, scale replicas from 2 to 4, and perform a zero-downtime `RollingUpdate` from `v1` to `v2`.

## Requirements
- Deployment name: `cats-vs-dogs`, Container name: `cats-vs-dogs`, Port: `5000`
- Service: `NodePort` on port `30080`
- Initial replicas: `2`, Scaled replicas: `4`
- Resources: CPU `100m`/`200m`, Memory `128Mi`/`256Mi`
- Strategy: `RollingUpdate` with `maxUnavailable: 0`, `maxSurge: 1`
- Readiness probe (`/ready`) and Liveness probe (`/health`)
- Separate `k8s/deployment.yaml` and `k8s/service.yaml`
- Docker `v1` and `v2` images

## Implementation
- [Dockerfile](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/Dockerfile): Multi-version build via `ARG APP_VERSION=v1` setting `IMAGE_VERSION`, served by Gunicorn on port `5000`.
- [deployment.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/deployment.yaml): Defines 2 replicas, `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`), CPU/Memory requests & limits, `/health` livenessProbe, and `/ready` readinessProbe.
- [service.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/service.yaml): Exposes port `5000` via `NodePort` `30080`.

## Commands in Execution Order

```bash
# 1. Build v1 and v2 Docker images
docker build --build-arg APP_VERSION=v1 -t cats-vs-dogs:v1 .
docker build --build-arg APP_VERSION=v2 -t cats-vs-dogs:v2 .

# 2. Deploy initial v1 Deployment and Service
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# 3. Verify 2 running Pods
kubectl rollout status deployment/cats-vs-dogs
kubectl get deployments,pods,svc -l app=cats-vs-dogs

# 4. Test application accessibility (v1)
curl -s http://localhost:30080/health
curl -s http://localhost:30080/version

# 5. Scale from 2 to 4 replicas
kubectl scale deployment/cats-vs-dogs --replicas=4
kubectl get pods -l app=cats-vs-dogs

# 6. Observe Pod load balancing across 4 replicas
for i in {1..6}; do curl -s http://localhost:30080/version; echo ""; done

# 7. Perform Rolling Update from v1 to v2
kubectl set image deployment/cats-vs-dogs cats-vs-dogs=cats-vs-dogs:v2
kubectl rollout status deployment/cats-vs-dogs
kubectl rollout history deployment/cats-vs-dogs

# 8. Verify v2 accessibility
curl -s http://localhost:30080/version
curl -s http://localhost:30080/health
```

## Expected Sample Outputs

- `kubectl get pods -l app=cats-vs-dogs` (initial): `2` Pods in `Running` state (`READY 1/1`).
- `kubectl get pods -l app=cats-vs-dogs` (after scale): `4` Pods in `Running` state (`READY 1/1`).
- `kubectl rollout status deployment/cats-vs-dogs`: `deployment "cats-vs-dogs" successfully rolled out`.
- `curl -s http://localhost:30080/version` (after update): JSON showing `"image_version": "v2"`, `"version": "v2"`, and rotating Pod hostnames.

## Verification Steps
1. Run `kubectl describe deployment cats-vs-dogs` to confirm `RollingUpdateStrategy: 0 max unavailable, 1 max surge`, `Limits` (`cpu: 200m, memory: 256Mi`), `Requests` (`cpu: 100m, memory: 128Mi`), and probes.
2. Open `http://localhost:30080` in a browser, cast votes for Cats and Dogs, and refresh to see Pod hostname changes.

## Required Screenshots
Save screenshots in `screenshots/Q1A/`:
1. `01-two-pods-running.png`: Output of `kubectl get deployments,pods,svc -l app=cats-vs-dogs` with 2 Pods.
2. `02-four-pods-scaled.png`: Output after scaling to 4 Pods.
3. `03-rolling-update-v2.png`: Output of `kubectl rollout status` and `kubectl rollout history`.
4. `04-app-browser-v2.png`: Browser showing `http://localhost:30080` running `v2` with votes and Pod hostname.

## Result
The Cats vs Dogs application is deployed on Docker Desktop Kubernetes with 2 replicas, exposed on NodePort `30080`, scaled to 4 replicas, and updated cleanly from `v1` to `v2` with zero downtime.
