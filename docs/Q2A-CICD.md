# Question 2(a): Automated CI/CD Pipeline (GitHub Actions & Self-Hosted Runner)

## Aim
Build an automated CI/CD pipeline using **GitHub Actions** that tests, containerizes, smoke-tests, and pushes the **Cats vs Dogs** image to Docker Hub with a Git commit SHA tag, then automatically deploys the updated version to local Docker Desktop Kubernetes via a **self-hosted runner**.

## Requirements
- Trigger automatically on `push` to `main`
- Run `pytest` automated tests on `ubuntu-latest`
- Build Docker image and run container smoke test
- Authenticate to Docker Hub using `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets
- Push image tagged with unique Git commit SHA (`v-<short-sha>`)
- Deploy on macOS `self-hosted` runner (restricted to trusted `main` branch)
- Use Helm when release is Helm-managed; wait for rollout and verify `/health`

## Implementation
- [.github/workflows/cicd.yaml](file:///Users/mani/Downloads/DevOps%20ETE/cats-vs-dogs-devops/.github/workflows/cicd.yaml): Two-stage `ci` → `deploy` workflow.

## Commands in Execution Order

### 1. Local Pre-Push Verification
```bash
pytest -v
git status
```

### 2. Configure GitHub Secrets (GitHub UI)
Add in **Repository → Settings → Secrets and variables → Actions**:
- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`

### 3. Setup macOS Self-Hosted Runner
```bash
mkdir -p ~/actions-runner && cd ~/actions-runner
# Copy download & tar commands from GitHub: Settings -> Actions -> Runners -> New self-hosted runner -> macOS
./config.sh --url https://github.com/<OWNER>/<REPO> --token <RUNNER_TOKEN>

# Start runner in foreground for exam demo (or ./svc.sh install && ./svc.sh start)
./run.sh
```

### 4. Trigger CI/CD Pipeline
```bash
# Make a visible change or commit on main and push
git add .
git commit -m "Trigger CI/CD pipeline build and Kubernetes rollout"
git push origin main
```

### 5. Monitor & Verify Deployment
```bash
# On local machine after GitHub Actions deploy job succeeds:
kubectl get deployments,pods -l app=cats-vs-dogs
helm history cats-vs-dogs   # If Helm-managed
curl -s http://localhost:30080/version
curl -s http://localhost:30080/health
```

## Expected Sample Outputs

- **GitHub Actions `ci` job**: All 13 Pytest tests pass, Docker smoke test receives HTTP 200 on `/health`, `/ready`, `/version`, `/results`, `/metrics`, and pushes `<DOCKERHUB_USERNAME>/cats-vs-dogs:v-<sha>`.
- **GitHub Actions `deploy` job**: Self-hosted runner runs `helm upgrade` (or `kubectl set image`), `kubectl rollout status` completes, and `curl -sf http://localhost:30080/health` returns `{"status": "healthy", ...}`.

## Verification Steps
1. Open **GitHub → Actions** tab and confirm both `ci` and `deploy` jobs have green checkmarks.
2. Check **Docker Hub** repository tags to confirm `v-<7-char-sha>` exists.
3. Open `http://localhost:30080` and verify the displayed version matches `v-<7-char-sha>`.

## Required Screenshots
Save screenshots in `screenshots/Q2A/`:
1. `01-github-secrets-runner.png`: GitHub Actions self-hosted runner showing `Idle`/`Active`.
2. `02-pipeline-success.png`: Completed GitHub Actions workflow run (`ci` + `deploy` green).
3. `03-dockerhub-tag.png`: Docker Hub showing pushed `v-<sha>` tag.
4. `04-k8s-updated-app.png`: Terminal/browser showing updated `v-<sha>` running on Kubernetes.

## Result
An automated CI/CD pipeline continuously validates code with Pytest, builds and smoke-tests Docker images, pushes SHA-tagged images to Docker Hub, and safely deploys updates to Docker Desktop Kubernetes through a `main`-restricted self-hosted runner.
