# Question 1(b): Advanced Kubernetes (Job, CronJob, ConfigMap, Secret) & Helm

## Aim
Manage non-sensitive configuration with `ConfigMap`, sensitive credentials with `Secret`, run one-time (`Job`) and scheduled (`CronJob`) operational tasks, package the application into a configurable **Helm** chart, demonstrate a theme/environment upgrade & rollback, and handle conflict-free migration from manual manifests to Helm.

## Requirements
- One-time `Job` validating config and generating an initial health report
- Scheduled `CronJob` running every minute (`* * * * *`)
- `ConfigMap` storing `APP_NAME`, `APP_ENV`, `APP_VERSION`, `APP_THEME`, `LOG_LEVEL`
- `Secret` storing dummy `DB_USERNAME`, `DB_PASSWORD` (never exposed in UI/API/logs)
- Complete Helm chart (`Chart.yaml`, `values.yaml`, templates for Deployment, Service, ConfigMap, Secret, Job, CronJob, `_helpers.tpl`)
- Helm install, upgrade, inspect, rollback, and migration from manual resources

## Implementation
- [configmap.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/configmap.yaml) & [secret.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/secret.yaml)
- [job.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/job.yaml) (calls `generate_health_report()`) & [cronjob.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/cronjob.yaml) (calls `run_maintenance()` every minute)
- [helm/cats-vs-dogs/](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/helm/cats-vs-dogs/Chart.yaml): Parameterized Helm chart with `checksum/config` annotation so ConfigMap upgrades automatically roll Pods.

## Commands in Execution Order

### Part A: Manual ConfigMap, Secret, Job, and CronJob

```bash
# 1. Apply ConfigMap and Secret
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl rollout restart deployment/cats-vs-dogs
kubectl rollout status deployment/cats-vs-dogs

# 2. Run one-time Job and inspect output
kubectl apply -f k8s/job.yaml
kubectl wait --for=condition=complete job/cats-vs-dogs-config-check --timeout=60s
kubectl get jobs
kubectl logs job/cats-vs-dogs-config-check

# 3. Create CronJob (* * * * *) and observe execution after ~60s
kubectl apply -f k8s/cronjob.yaml
kubectl get cronjobs
sleep 65
kubectl get jobs -l task=maintenance
kubectl logs -l task=maintenance --tail=20
```

### Part B: Conflict-Free Migration to Helm & Lifecycle

```bash
# 4. Clean cutover from manual manifests to Helm (prevents Helm ownership conflicts)
kubectl delete -f k8s/ --ignore-not-found

# 5. Lint and install Helm release
helm lint ./helm/cats-vs-dogs
helm install cats-vs-dogs ./helm/cats-vs-dogs

# 6. Inspect Helm release
helm list
helm status cats-vs-dogs
helm get values cats-vs-dogs

# 7. Perform configuration upgrade (change theme to "dark" and env to "staging")
helm upgrade cats-vs-dogs ./helm/cats-vs-dogs \
  --reuse-values \
  --set config.appTheme=dark \
  --set config.appEnv=staging

kubectl rollout status deployment/cats-vs-dogs
curl -s http://localhost:30080/version

# 8. Inspect history and roll back to revision 1
helm history cats-vs-dogs
helm rollback cats-vs-dogs 1
kubectl rollout status deployment/cats-vs-dogs
helm history cats-vs-dogs
```

*(Note: For zero-downtime in-place adoption without deleting existing manual resources, label/annotate the manual resources with `app.kubernetes.io/managed-by=Helm`, `meta.helm.sh/release-name=cats-vs-dogs`, and `meta.helm.sh/release-namespace=default`, delete the manual one-time Job, and run `helm upgrade --install cats-vs-dogs ./helm/cats-vs-dogs`.)*

## Expected Sample Outputs

- `kubectl logs job/cats-vs-dogs-config-check`: JSON report showing `"config_valid": true`, `"db_credentials_injected": true` (without printing password), and `"datastore_status": "ok"`.
- `kubectl get cronjobs`: `cats-vs-dogs-maintenance` with schedule `* * * * *`.
- `helm list`: `cats-vs-dogs` in status `deployed`.
- `helm history cats-vs-dogs`: Revisions `1` (initial), `2` (theme=dark, env=staging), `3` (rollback to 1).

## Verification Steps
1. Check `http://localhost:30080` after Step 7 — the page visibly switches to the **dark** theme and displays `staging`.
2. Confirm `DB_USERNAME` and `DB_PASSWORD` do not appear anywhere in `curl -s http://localhost:30080/`, `/results`, `/health`, or Pod logs.

## Required Screenshots
Save screenshots in `screenshots/Q1B/`:
1. `01-job-and-cronjob.png`: `kubectl get jobs`, `kubectl get cronjobs`, and Job logs.
2. `02-configmap-secret.png`: `kubectl get configmap,secret` and `kubectl describe`.
3. `03-helm-list-history.png`: `helm list`, `helm history cats-vs-dogs`.
4. `04-helm-upgrade-theme.png`: Browser showing dark theme & `staging` environment after `helm upgrade`.

## Result
ConfigMap, Secret, Job, CronJob, and a fully parameterized Helm chart were deployed, upgraded, inspected, and rolled back cleanly without resource ownership conflicts.
