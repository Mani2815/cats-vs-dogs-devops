# Question 2(b): Monitoring, Alerting & Failure Simulation (Prometheus, Alertmanager, Grafana)

## Aim
Instrument the **Cats vs Dogs** application with Prometheus metrics, deploy a lightweight **Prometheus + Blackbox Exporter + Alertmanager + Local Webhook + Grafana** stack on Docker Desktop Kubernetes, configure alert rules, visualize metrics in Grafana, and demonstrate failure detection and recovery by scaling replicas to zero.

## Requirements
- Expose `/metrics`: request count, request latency, HTTP error count, process CPU usage, process memory usage, and availability (`app_up`)
- Probe application availability externally using **Blackbox Exporter** so outages are detected even when all Pods disappear
- Alert rules (`for: 15s–30s`): Application Unavailable, High CPU, High Memory, High HTTP Error Rate
- Alertmanager configured with a working local webhook receiver (and optional SMTP email documentation)
- Importable Grafana dashboard JSON with preconfigured Prometheus datasource
- End-to-end failure simulation (scale to 0 → verify alert firing → webhook logs → restore → verify resolution)

## Implementation
- [app.py](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/app.py): Instrumented with `prometheus_client` (`http_requests_total`, `http_request_duration_seconds`, `http_errors_total`, `votes_total`, `app_up`, `app_process_cpu_seconds_total`, `app_process_memory_bytes`).
- [prometheus.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/prometheus.yaml), [alert-rules.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/alert-rules.yaml), [blackbox.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/blackbox.yaml), [alertmanager.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/alertmanager.yaml), [grafana.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/grafana.yaml), [grafana-dashboard.json](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/monitoring/grafana-dashboard.json).

## Commands in Execution Order

### 1. Deploy the Monitoring Stack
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

### 2. Generate Normal Traffic
```bash
for i in {1..10}; do
  curl -s http://localhost:30080/results >/dev/null
  curl -s -X POST http://localhost:30080/vote -H "Content-Type: application/json" -d '{"choice":"cats"}' >/dev/null
done
```

### 3. Simulate Failure (Scale to Zero)
```bash
# 1. Scale replicas to 0
kubectl scale deployment/cats-vs-dogs --replicas=0
kubectl get pods -l app=cats-vs-dogs

# 2. Verify application unavailability
curl -i --max-time 3 http://localhost:30080/health

# 3. Wait ~25 seconds for Blackbox probe & Prometheus rule evaluation (for: 15s)
sleep 25

# 4. Verify Prometheus detects failure & firing alert
curl -s http://localhost:30090/api/v1/alerts | python3 -m json.tool

# 5. Verify Alertmanager receives & routes alert to local webhook
curl -s http://localhost:30093/api/v2/alerts | python3 -m json.tool
kubectl logs -n monitoring deploy/alert-webhook --tail=30
```

### 4. Restore Application & Verify Recovery
```bash
# 6. Restore replicas to 2
kubectl scale deployment/cats-vs-dogs --replicas=2
kubectl rollout status deployment/cats-vs-dogs

# 7. Verify application recovery
curl -s http://localhost:30080/health

# 8. Wait ~25s and verify alert resolves in Prometheus & webhook logs
sleep 25
curl -s http://localhost:30090/api/v1/alerts | python3 -m json.tool
kubectl logs -n monitoring deploy/alert-webhook --tail=30
```

*(Note: Helper scripts `./scripts/simulate-failure.sh` and `./scripts/restore.sh 2` automate steps 3 and 4.)*

## Expected Sample Outputs

- During failure: `probe_success{job="cats-vs-dogs-blackbox"}` drops to `0`, `CatsVsDogsApplicationUnavailable` transitions `pending` → `firing`, and `alert-webhook` logs `"status": "firing"`.
- After restore: `probe_success` returns to `1`, running Pods return to `2`, and `alert-webhook` logs `"status": "resolved"`.

## Verification Steps
1. Open Prometheus UI at `http://localhost:30090/targets` and `/alerts`.
2. Open Alertmanager UI at `http://localhost:30093`.
3. Open Grafana at `http://localhost:30030` (`admin` / `admin`) → **Dashboards → Cats vs Dogs - DevOps Monitoring** and observe availability drop to `DOWN` (`0`), Pods drop to `0`, and recovery back to `UP` (`1`).

## Required Screenshots
Save screenshots in `screenshots/Q2B/`:
1. `01-prometheus-targets-alerts.png`: Prometheus `/alerts` showing `CatsVsDogsApplicationUnavailable` in `FIRING` state.
2. `02-alertmanager-webhook.png`: Alertmanager UI + `kubectl logs -n monitoring deploy/alert-webhook` showing received alert payload.
3. `03-grafana-failure-recovery.png`: Grafana dashboard showing outage dip and recovery spike.

## Result
Full-stack observability is operational with Prometheus scraping, Blackbox availability probing, Alertmanager webhook routing, and Grafana visualization accurately detecting and recovering from a complete Pod outage.
