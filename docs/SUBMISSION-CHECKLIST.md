# Examination Submission Evidence Checklist

Use this checklist to verify all files, command outputs, and screenshots before final submission.

---

## Q1(a): Kubernetes Deployment
- [ ] Deployment YAML: [k8s/deployment.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/deployment.yaml)
- [ ] Service YAML: [k8s/service.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/service.yaml)
- [ ] Screenshot `screenshots/Q1A/01-two-pods-running.png`: `kubectl get pods` showing 2 running Pods
- [ ] Screenshot `screenshots/Q1A/02-four-pods-scaled.png`: `kubectl get pods` showing 4 running Pods after `kubectl scale`
- [ ] Screenshot `screenshots/Q1A/03-rolling-update-v2.png`: `kubectl rollout status` & `kubectl rollout history` for v1 → v2
- [ ] Screenshot `screenshots/Q1A/04-app-browser-v2.png`: Browser (`http://localhost:30080`) or `curl` showing v2 accessibility and Pod hostname

## Q1(b): Advanced Kubernetes & Helm
- [ ] Job & CronJob YAML: [k8s/job.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/job.yaml), [k8s/cronjob.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/cronjob.yaml)
- [ ] ConfigMap & Secret YAML: [k8s/configmap.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/configmap.yaml), [k8s/secret.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/k8s/secret.yaml)
- [ ] Helm chart directory: [helm/cats-vs-dogs/](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/helm/cats-vs-dogs/Chart.yaml)
- [ ] Screenshot `screenshots/Q1B/01-job-and-cronjob.png`: `kubectl get jobs`, `kubectl get cronjobs`, and logs
- [ ] Screenshot `screenshots/Q1B/02-configmap-secret.png`: `kubectl get configmap,secret`
- [ ] Screenshot `screenshots/Q1B/03-helm-list-history.png`: `helm list` and `helm history cats-vs-dogs`
- [ ] Screenshot `screenshots/Q1B/04-helm-upgrade-theme.png`: App UI showing upgraded theme (`dark`) and environment (`staging`)

## Q2(a): Automated CI/CD Pipeline
- [ ] GitHub Actions pipeline YAML: [.github/workflows/cicd.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/.github/workflows/cicd.yaml)
- [ ] Screenshot `screenshots/Q2A/01-github-secrets-runner.png`: GitHub Secrets configured + self-hosted runner online
- [ ] Screenshot `screenshots/Q2A/02-pipeline-success.png`: GitHub Actions `ci` and `deploy` jobs green
- [ ] Screenshot `screenshots/Q2A/03-dockerhub-tag.png`: Docker Hub showing `v-<short-sha>` image tag
- [ ] Screenshot `screenshots/Q2A/04-k8s-updated-app.png`: Updated deployment pods & accessible `http://localhost:30080/version`

## Q2(b): Monitoring & Alerting
- [ ] Prometheus, Alert Rules, Blackbox, Alertmanager & Grafana files: [monitoring/](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/prometheus.yaml)
- [ ] Screenshot `screenshots/Q2B/01-prometheus-targets-alerts.png`: Prometheus showing `CatsVsDogsApplicationUnavailable` in `FIRING` state
- [ ] Screenshot `screenshots/Q2B/02-alertmanager-webhook.png`: Alertmanager UI + `alert-webhook` logs showing received alert
- [ ] Screenshot `screenshots/Q2B/03-grafana-failure-recovery.png`: Grafana dashboard showing outage and recovery
- [ ] Brief written analysis of application failure & recovery (documented in [Q2B-Monitoring.md](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/docs/Q2B-Monitoring.md))
