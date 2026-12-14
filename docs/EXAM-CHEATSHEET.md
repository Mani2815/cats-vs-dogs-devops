# Examination Cheat Sheet (MCA523-5 Practical)

Essential commands in exact execution order for a 3-hour practical examination.

---

## 0. Pre-Flight & Pytest
```bash
cd cats-vs-dogs-devops
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```

## 1. Docker Build (v1 & v2)
```bash
docker build --build-arg APP_VERSION=v1 -t cats-vs-dogs:v1 .
docker build --build-arg APP_VERSION=v2 -t cats-vs-dogs:v2 .
```

## 2. Q1(a) — Kubernetes Deployment, Scale & Rolling Update
```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl get deployments,pods,svc -l app=cats-vs-dogs
curl -s http://localhost:30080/health && echo ""

# Scale 2 -> 4
kubectl scale deployment/cats-vs-dogs --replicas=4
kubectl get pods -l app=cats-vs-dogs

# Rolling update v1 -> v2
kubectl set image deployment/cats-vs-dogs cats-vs-dogs=cats-vs-dogs:v2
kubectl rollout status deployment/cats-vs-dogs
kubectl rollout history deployment/cats-vs-dogs
curl -s http://localhost:30080/version && echo ""
```

## 3. Q1(b) — ConfigMap, Secret, Job, CronJob & Helm
```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl rollout restart deployment/cats-vs-dogs

kubectl apply -f k8s/job.yaml
kubectl wait --for=condition=complete job/cats-vs-dogs-config-check --timeout=60s
kubectl get jobs
kubectl logs job/cats-vs-dogs-config-check

kubectl apply -f k8s/cronjob.yaml
kubectl get cronjobs
sleep 65 && kubectl get jobs -l task=maintenance

# Migrate cleanly to Helm
kubectl delete -f k8s/ --ignore-not-found
helm lint ./helm/cats-vs-dogs
helm install cats-vs-dogs ./helm/cats-vs-dogs
helm list

# Upgrade theme & environment, then rollback
helm upgrade cats-vs-dogs ./helm/cats-vs-dogs --reuse-values --set config.appTheme=dark --set config.appEnv=staging
kubectl rollout status deployment/cats-vs-dogs
curl -s http://localhost:30080/version && echo ""
helm history cats-vs-dogs
helm rollback cats-vs-dogs 1
```

## 4. Q2(a) — GitHub Actions CI/CD & Self-Hosted Runner
```bash
# In ~/actions-runner:
./run.sh

# Push to main to trigger CI -> Docker Hub -> Self-hosted Deploy
git add . && git commit -m "Demo CI/CD rollout" && git push origin main
kubectl get pods -l app=cats-vs-dogs
curl -s http://localhost:30080/version && echo ""
```

## 5. Q2(b) — Prometheus, Alertmanager, Grafana & Failure Simulation
```bash
kubectl apply -f monitoring/prometheus.yaml
kubectl apply -f monitoring/alert-rules.yaml
kubectl apply -f monitoring/blackbox.yaml
kubectl apply -f monitoring/alertmanager.yaml
kubectl create configmap grafana-dashboard --from-file=cats-vs-dogs.json=monitoring/grafana-dashboard.json -n monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f monitoring/grafana.yaml
kubectl get pods,svc -n monitoring

# Simulate outage -> alert firing -> restore
./scripts/simulate-failure.sh
./scripts/restore.sh 2
```

## 6. URLs Quick Reference
- App: `http://localhost:30080`
- Prometheus: `http://localhost:30090`curl -s http://localhost:30080/health | python3 -m json.tool

curl -s http://localhost:30080/version | python3 -m json.tool

open http://localhost:30080
- Alertmanager: `http://localhost:30093`
- Grafana: `http://localhost:30030` (`admin` / `admin`)
