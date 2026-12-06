# FraudOps Deployment and Operations

## 1. Overview

FraudOps can run directly on a development machine, as two local Docker containers, or as two managed services on Google Cloud Run. All three environments serve the same frozen experimental artifacts through the FastAPI backend. The Streamlit frontend consumes the API rather than loading the artifacts directly.

This guide covers application deployment, not reproduction of the experiments. Training and evaluation remain offline processes in the notebooks. See [Architecture](ARCHITECTURE.md), [Methodology](METHODOLOGY.md) and [API](API.md).

The cloud deployment was initially provisioned manually using the Google Cloud CLI. Subsequent application releases are automated through GitHub Actions. The repository does not contain a complete infrastructure-as-code definition; creating a new cloud environment requires an administrator to configure the resources and permissions described below.

## 2. Prerequisites

| Tool | Purpose |
|---|---|
| Git | Source control |
| Python 3.12 and uv | Local development and locked dependencies |
| Docker Engine/Desktop with Buildx and Compose | Container builds and local integration |
| Google Cloud CLI (`gcloud`) | Cloud administration and manual deployment |
| GitHub CLI (`gh`) | Optional GitHub administration and workflow inspection |
| curl and jq | HTTP and JSON validation |

Use the dependency versions recorded in `uv.lock`. The Dockerfile and CI workflow use uv `0.13.1`. Local development has been validated on Apple Silicon (ARM64); GitHub Actions builds and the Cloud Run deployment use Linux AMD64.

LightGBM requires an OpenMP runtime. On macOS with Homebrew, install `libomp` if needed. On Debian/Ubuntu, install `libgomp1`. The Dockerfile installs `libgomp1` automatically.

Clone the repository and enter its root directory:

```bash
git clone https://github.com/martim-q-pfelix23/fraudops-human-ai-review.git
cd fraudops-human-ai-review
uv sync --locked
```

The four versioned files under `data/processed/dashboard/` are sufficient to run the application:

- `analyst_capacities.csv`
- `capacity_results.csv`
- `final_strategy_results.csv`
- `test_decisions.parquet`

The raw FiFAR dataset is not required for serving the dashboard. It is required to reproduce the experimental notebooks.

## 3. Local development

Run the backend in one terminal:

```bash
uv run --locked uvicorn api:app --host 127.0.0.1 --port 8000
```

Run the frontend in another terminal:

```bash
API_BASE_URL=http://127.0.0.1:8000 API_AUTH_MODE=none \
  uv run --locked streamlit run app.py --server.address=127.0.0.1 --server.port=8501
```

| Resource | URL |
|---|---|
| Dashboard | <http://127.0.0.1:8501> |
| API health | <http://127.0.0.1:8000/health> |
| Swagger UI | <http://127.0.0.1:8000/docs> |

Validate the API:

```bash
curl --fail --silent --show-error http://127.0.0.1:8000/health
```

Expected response: `{"status":"ok"}`.

Run quality checks from the repository root:

```bash
uv run --locked ruff check src tests app.py api.py
uv run --locked ruff format --check src tests app.py api.py
uv run --locked python -m pytest -q
```

The baseline suite contains 28 test cases. A successful test run does not exercise all cloud authentication or browser interactions.

## 4. Docker Compose

The shared [Dockerfile](../Dockerfile) defines a base stage and two application targets (`backend` and `frontend`). Both use Python 3.12 on Debian Bookworm Slim, locked runtime dependencies and a non-root user (UID 10001). Only the backend target includes the dashboard artifacts. The base currently contains the full runtime dependency set for both targets.

Start both services:

```bash
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 120
docker compose ps
```

Open <http://127.0.0.1:8501>. The [Compose configuration](../compose.yaml) publishes only the frontend port on the host loopback interface. The backend is accessible from the frontend over the Compose network at `http://backend:8000`. Compose waits for the backend health check before starting the frontend.

Validate internal communication:

```bash
docker compose exec -T frontend python - <<'PY'
import httpx2

response = httpx2.get("http://backend:8000/health", timeout=10)
response.raise_for_status()
assert response.json() == {"status": "ok"}
PY
```

Inspect or stop the services:

```bash
docker compose logs --tail=50 backend frontend
docker compose down
```

If port 8501 is already occupied, stop the conflicting local Streamlit process or container before starting Compose. The backend port is intentionally not published to the host.

## 5. Runtime configuration

| Variable | Default | Cloud configuration |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8000` | Backend Cloud Run HTTPS service URL |
| `API_AUTH_MODE` | `none` | `google` |
| `STREAMLIT_BROWSER_GATHER_USAGE_STATS` | Streamlit default | `false` |

Compose sets `API_BASE_URL=http://backend:8000` and uses the default unauthenticated mode. The cloud frontend obtains a Google identity token for the backend URL and sends it in the `Authorization: Bearer` header. The browser does not need Google credentials.

The frontend uses a 30-second HTTPX2 timeout. The backend container listens on port 8000 and the frontend on port 8501, both on `0.0.0.0`. Cloud Run must be configured with these ports because the container commands use fixed port numbers.

Never use `API_AUTH_MODE=none` as a workaround for cloud authentication failures. Never commit tokens, credential files or service account keys.

## 6. Google Cloud environment

The reference deployment uses:

| Resource | Value |
|---|---|
| Project ID | `fraudops-portfolio-2026` |
| Region | `europe-west1` (Belgium) |
| Artifact Registry repository | `fraudops` |
| Cloud Run backend | `fraudops-backend` |
| Cloud Run frontend | `fraudops-frontend` |
| Runtime identities | `fraudops-backend`, `fraudops-frontend` |
| CI/CD identity | `fraudops-deployer` |
| Workload Identity Pool | `fraudops-github` |
| Workload Identity Provider | `github-provider` |

Public dashboard: <https://fraudops-frontend-o76epk3gha-ew.a.run.app>.

The URL refers to the reference deployment, not a promise of permanent availability. It may become unavailable if the trial expires or the service is disabled.

### 6.1 Administrator setup

The following commands are for an authorised administrator setting up a new environment. Existing resources in the reference project must not be recreated. Review billing and permissions before provisioning resources.

```bash
gcloud auth login
export PROJECT_ID="your-project-id"
export REGION="europe-west1"
export REPOSITORY="fraudops"
export REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}"
export BACKEND_SA="fraudops-backend@${PROJECT_ID}.iam.gserviceaccount.com"
export FRONTEND_SA="fraudops-frontend@${PROJECT_ID}.iam.gserviceaccount.com"
export DEPLOYER_SA="fraudops-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
```

For the existing reference deployment, use `fraudops-portfolio-2026` as the project ID. For a new environment, create a dedicated project and link it to an eligible billing account through the Google Cloud console first. A billing account is required even for Free Tier use.

```bash
gcloud config set project "$PROJECT_ID"
gcloud billing projects describe "$PROJECT_ID"
gcloud services enable \
  iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com \
  cloudresourcemanager.googleapis.com artifactregistry.googleapis.com \
  run.googleapis.com --project="$PROJECT_ID"
```

Create dedicated service accounts if they do not already exist:

```bash
for ACCOUNT in fraudops-backend fraudops-frontend fraudops-deployer; do
  gcloud iam service-accounts create "$ACCOUNT" --project="$PROJECT_ID"
done
```

Create a regional Docker repository:

```bash
gcloud artifacts repositories create "$REPOSITORY" \
  --repository-format=docker --location="$REGION" \
  --description="FraudOps frontend and backend container images" \
  --disable-vulnerability-scanning --project="$PROJECT_ID"
```

Automatic paid vulnerability scanning is disabled in the reference environment for cost control. This is a security limitation, not evidence that images are free of vulnerabilities.

Configure IAM and the GitHub OIDC trust relationship as described in [Security](SECURITY.md). The deployer requires permissions on the existing services, repository and runtime service accounts; it is not responsible for initial infrastructure provisioning.

### 6.2 Build and publish images manually

Routine releases should use CI/CD. Manual builds are useful for initial provisioning or controlled recovery. Use a clean, committed working tree to make the image tag traceable. Coordinate with GitHub Actions so that no deployment is running concurrently.

```bash
git status --short
export IMAGE_TAG="$(git rev-parse HEAD)"
gcloud auth configure-docker "${REGION}-docker.pkg.dev"

for TARGET in backend frontend; do
  docker buildx build --platform linux/amd64 --target "$TARGET" \
    --tag "$REGISTRY/$TARGET:$IMAGE_TAG" --load .
  docker image inspect "$REGISTRY/$TARGET:$IMAGE_TAG" \
    --format '{{.Os}}/{{.Architecture}}'
  docker push "$REGISTRY/$TARGET:$IMAGE_TAG"
done
```

Each architecture check must return `linux/amd64` before pushing the respective image. Do not overwrite an existing deployed commit tag without understanding that tags are mutable. A rebuild of the same commit is not guaranteed to have the same digest, even with locked Python dependencies.

### 6.3 Initial backend deployment

```bash
gcloud run deploy fraudops-backend \
  --image="$REGISTRY/backend:$IMAGE_TAG" \
  --region="$REGION" --project="$PROJECT_ID" \
  --platform=managed --service-account="$BACKEND_SA" \
  --port=8000 --cpu=1 --memory=512Mi \
  --min=0 --max=1 --concurrency=10 --timeout=60s \
  --cpu-throttling --no-cpu-boost --ingress=all \
  --no-allow-unauthenticated \
  --startup-probe="httpGet.path=/health,httpGet.port=8000,periodSeconds=5,timeoutSeconds=3,failureThreshold=10" \
  --liveness-probe="httpGet.path=/health,httpGet.port=8000,periodSeconds=30,timeoutSeconds=5,failureThreshold=3"
```

Grant the frontend runtime identity permission to invoke only this backend:

```bash
gcloud run services add-iam-policy-binding fraudops-backend \
  --region="$REGION" --project="$PROJECT_ID" \
  --member="serviceAccount:$FRONTEND_SA" --role=roles/run.invoker

export BACKEND_URL="$(gcloud run services describe fraudops-backend \
  --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
```

Confirm the backend URL is nonempty and the service rejects anonymous requests before deploying the frontend. The backend uses an externally reachable endpoint protected by IAM, not private network ingress.

### 6.4 Initial frontend deployment

```bash
gcloud run deploy fraudops-frontend \
  --image="$REGISTRY/frontend:$IMAGE_TAG" \
  --region="$REGION" --project="$PROJECT_ID" \
  --platform=managed --service-account="$FRONTEND_SA" \
  --port=8501 --cpu=1 --memory=512Mi \
  --min=0 --max=1 --concurrency=10 --timeout=900s \
  --cpu-throttling --no-cpu-boost --ingress=all \
  --allow-unauthenticated \
  --set-env-vars="API_BASE_URL=${BACKEND_URL},API_AUTH_MODE=google,STREAMLIT_BROWSER_GATHER_USAGE_STATS=false" \
  --startup-probe="httpGet.path=/_stcore/health,httpGet.port=8501,periodSeconds=5,timeoutSeconds=3,failureThreshold=10" \
  --liveness-probe="httpGet.path=/_stcore/health,httpGet.port=8501,periodSeconds=30,timeoutSeconds=5,failureThreshold=3"

export FRONTEND_URL="$(gcloud run services describe fraudops-frontend \
  --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
```

This command makes the frontend publicly accessible. Verify the dashboard and the backend authentication boundary before sharing the URL.

### 6.5 Service settings

| Setting | Backend | Frontend |
|---|---|---|
| CPU | 1 vCPU | 1 vCPU |
| Memory | 512 MiB | 512 MiB |
| Service-level minimum instances | 0 | 0 |
| Service-level maximum instances | 1 | 1 |
| Maximum concurrency per instance | 10 | 10 |
| Request timeout | 60 seconds | 900 seconds |
| Billing | Request-based | Request-based |
| Startup and liveness path | `/health` | `/_stcore/health` |
| Access | IAM-authenticated | Public |

The frontend timeout accommodates Streamlit WebSockets. A reconnect can start another request; the timeout is not a total session-duration or cost limit. These settings are initial portfolio-scale choices, not validated production capacity limits.

## 7. Continuous integration and deployment

The workflow is defined in [`.github/workflows/ci.yaml`](../.github/workflows/ci.yaml) and appears in GitHub as **Continuous Integration**. It runs on pushes and pull requests targeting `main`, and supports manual dispatch.

| Job | Responsibility |
|---|---|
| Python Quality | Install locked dependencies, run Ruff linting and formatting checks, execute Pytest |
| Docker Integration | Build both targets, start Compose, validate frontend health and backend HTTP communication, stop containers |
| Cloud Deployment | Build AMD64 images, authenticate using WIF, push images, update Cloud Run services and validate selected endpoints |

Cloud Deployment depends on both preceding jobs and is eligible only on `main` for push or manual dispatch events. Pull requests never deploy. The `main` branch requires the two CI checks; Cloud Deployment is not a required pull-request check.

### 7.1 GitHub variables

Configure these repository variables under **Settings > Secrets and variables > Actions > Variables**:

| Variable | Value or format |
|---|---|
| `GCP_PROJECT_ID` | Target project ID |
| `GCP_REGION` | `europe-west1` |
| `GCP_REPOSITORY` | `fraudops` |
| `GCP_DEPLOYER_SA` | Deployer service account email |
| `GCP_WIF_PROVIDER` | `projects/PROJECT_NUMBER/locations/global/workloadIdentityPools/fraudops-github/providers/github-provider` |

These identifiers are configuration rather than private credentials. The deploy job obtains short-lived access and identity tokens through `google-github-actions/auth@v3`. WIF restricts the trusted repository, owner, branch, workflow and event. Refer to [Security](SECURITY.md) for the IAM bindings, including the custom permission needed to move deployment tags.

### 7.2 Release flow

1. Create a feature branch, push changes and open a pull request.
2. Wait for Python Quality and Docker Integration to pass. Cloud Deployment is skipped on the PR.
3. Merge into `main` and inspect the new workflow execution in the Actions tab.
4. The deploy job checks that its commit matches the current `main` head and whether the push changes application-relevant files.
5. If deployment is required, it builds both images for Linux AMD64, tags them with the full Git SHA, then authenticates and publishes them.
6. It updates the backend followed by the frontend using `gcloud run services update --image`. Existing runtime settings and IAM policies are retained.
7. After each successful service update, it moves that image's `deployed` tag. The tag is a retention marker, not proof that the final smoke tests passed.
8. The workflow tests public frontend health, anonymous backend rejection, authenticated backend health and three expected overview values.

The job serialises cloud deployments using the `fraudops-production` concurrency group. It does not cancel an in-progress deployment, but pending workflow executions may be superseded. The stale-commit check reduces, rather than eliminates, the possibility of deploying an outdated commit.

### 7.3 Avoiding unnecessary image publication

A push that changes only the following paths skips the build, authentication, publication and deployment steps, while CI still runs:

- `README.md`
- `docs/**`
- `.github/artifact-registry-cleanup.json`
- `.github/workflows/ci.yaml`

This is a release policy, not a complete dependency analysis. Both images are rebuilt when any non-excluded path changes. For example, a test-only change can still trigger deployment. README is copied into the shared Docker base for package installation, but README-only changes intentionally do not trigger a cloud release.

The comparison is against the previous push commit, not the last successful cloud release. If a deployment fails and the next push is documentation-only, recover the pending application release using a manual dispatch from `main`. Manual dispatch bypasses the path filter but still runs CI and the stale-commit check. It rebuilds and publishes both images, so avoid using it merely to test documentation edits.

## 8. Deployment validation

Obtain the current service URLs if the shell variables are not already set:

```bash
export BACKEND_URL="$(gcloud run services describe fraudops-backend \
  --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
export FRONTEND_URL="$(gcloud run services describe fraudops-frontend \
  --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
```

### 8.1 HTTP checks

```bash
curl --fail --silent --show-error --max-time 60 "$FRONTEND_URL/_stcore/health"
curl -i --max-time 60 "$BACKEND_URL/health"
```

Expect HTTP 200 from the frontend and HTTP 401 or 403 from the anonymous backend request.

From an administrator account authorised to invoke the backend:

```bash
TOKEN="$(gcloud auth print-identity-token)"
curl --fail --silent --show-error --max-time 60 \
  -H "Authorization: Bearer $TOKEN" "$BACKEND_URL/health"
curl --fail --silent --show-error --max-time 60 \
  -H "Authorization: Bearer $TOKEN" \
  "$BACKEND_URL/api/v1/scenarios/50/overview" | jq -e '
    .alerts_processed == 4457 and
    .human_reviews == 2026 and
    .ai_decisions == 2431
  '
unset TOKEN
```

Never print or share the identity token. The workflow uses a token issued for its own deployer identity rather than a personal account.

### 8.2 Browser and revision checks

Open the frontend URL in a private browser window. Confirm that the dashboard renders without Google login, that all five capacity options work, and that charts and tables contain data. Check backend logs for successful requests during this exercise.

```bash
gcloud run services list --region="$REGION" --project="$PROJECT_ID"
for SERVICE in fraudops-backend fraudops-frontend; do
  gcloud run revisions list --service="$SERVICE" \
    --region="$REGION" --project="$PROJECT_ID"
  gcloud run services describe "$SERVICE" \
    --region="$REGION" --project="$PROJECT_ID" \
    --format='yaml(status.traffic,spec.template.spec.containers)'
done

gcloud artifacts docker images list "$REGISTRY" --include-tags
```

Check that both services are ready, traffic is directed to the intended revisions, and the `deployed` tags identify the images corresponding to those revisions. When comparing images, use resolved revision digests rather than assuming a mutable tag still points to the original content.

The successful automated deployment of 6 December 2026 published both services from commit `b79a726616b0db7fca07840052444b68bb5ff403`. This is a historical validation, not a requirement for later releases.

## 9. Observability and troubleshooting

Cloud Run produces request, container and system logs and native monitoring metrics. The project does not deploy a separate observability stack or distributed tracing system.

```bash
gcloud run services logs read fraudops-backend \
  --region="$REGION" --project="$PROJECT_ID" --limit=40
gcloud run services logs read fraudops-frontend \
  --region="$REGION" --project="$PROJECT_ID" --limit=40
```

In Logs Explorer, filter the two services with:

```text
resource.type="cloud_run_revision"
resource.labels.service_name=~"^fraudops-(frontend|backend)$"
```

Add `httpRequest.status>=500` to inspect server errors, or `(httpRequest.status=401 OR httpRequest.status=403)` to inspect authentication failures. For backend latency, filter by the backend service name and `httpRequest.latency>"1s"`.

In Cloud Monitoring, inspect request count, latency, instance count, startup latency, CPU utilisation and memory utilisation. Streamlit WebSocket durations can affect frontend latency metrics; examine backend request latency separately.

The startup probes check that each application responds before serving normal traffic. Liveness probes detect unresponsive processes and allow the platform to terminate failing instances. Neither probe checks the validity of the experimental data; the frontend probe does not test its connection to the backend.

### 9.1 Recorded performance sample

On 6 December 2026, five consecutive authenticated requests to `/api/v1/scenarios/50/overview` returned HTTP 200. Client-observed total times were 166.783, 153.294, 153.848, 166.523 and 158.163 ms (mean 159.7222 ms; median 158.163 ms).

This is a small connectivity and latency sample including network overhead. It is not a load test, a cold-start measurement, an availability SLA or evidence of production throughput.

### 9.2 Common failure modes

| Symptom | Diagnostic action |
|---|---|
| Compose frontend cannot bind port 8501 | Check for an existing local Streamlit process or Docker container |
| Cloud Run startup failure | Inspect container logs, image architecture, listening port and configured probes |
| Backend returns 403 anonymously | Expected; do not make the backend public |
| Backend returns 401/403 to the frontend | Check `API_AUTH_MODE`, token audience, runtime service account and backend IAM binding |
| Frontend health succeeds but dashboard fails | Check frontend logs and authenticated backend requests; health alone does not validate the application |
| WIF authentication fails | Check provider state, repository variables, OIDC claims, workflow path, branch and event restrictions |
| Registry tag update fails with `artifactregistry.tags.delete` | Verify the custom tag-management permission on the repository; do not grant broad administrator roles |
| Deployment succeeds but smoke tests fail | Inspect both services and current traffic; consider a coordinated rollback |
| Registry size remains high after image deletion | Check for remaining manifests and allow for unreferenced layer garbage collection |

## 10. Recovery and rollback

The deployment is sequential, not atomic. A failure may leave different frontend and backend releases active. The workflow does not automatically roll back either service.

If a job fails, inspect the failed step and Cloud Run traffic before retrying. Re-running a failed job can rebuild and publish images from the same commit, potentially producing different digests and additional temporary storage. If the workflow commit is outdated, the stale-commit check may skip the deployment; recover using the current `main` after reviewing the changes.

### 10.1 Traffic rollback

List revisions and identify a known compatible frontend/backend pair. Do not assume the immediately preceding revisions correspond to a complete compatible release.

```bash
gcloud run revisions list --service=fraudops-backend --region="$REGION"
gcloud run revisions list --service=fraudops-frontend --region="$REGION"
```

For each affected service, substitute a verified existing revision:

```bash
gcloud run services update-traffic fraudops-backend \
  --region="$REGION" --project="$PROJECT_ID" \
  --to-revisions="BACKEND_REVISION=100"
gcloud run services update-traffic fraudops-frontend \
  --region="$REGION" --project="$PROJECT_ID" \
  --to-revisions="FRONTEND_REVISION=100"
```

Cloud Run retains the imported image for an existing revision; deleting the original registry version does not by itself remove that revision. However, a deleted registry image cannot be used for a new deployment unless restored or rebuilt. A deleted Cloud Run revision is not a rollback target.

After a rollback, run the checks in Section 8 again. Inspect `status.traffic`, since the latest service template may still describe a newer image. Reconcile the `deployed` tags with the actual serving revisions if their image versions still exist in the registry. If a previous image has already been deleted, do not move a tag to a different digest and pretend it represents that revision. Record the rollback and restore or rebuild the required version if necessary.

Before the next routine release, review the traffic configuration. If an explicit rollback pinned traffic to an older revision, an image update alone may not route traffic to the new revision. When the latest revision is verified and intended to serve all traffic, an administrator can use `gcloud run services update-traffic SERVICE --to-latest --region="$REGION" --project="$PROJECT_ID"`.

## 11. Cost control and Artifact Registry maintenance

The design targets low-cost portfolio usage, not a contractual zero-cost service. The reference environment was created under a Google Cloud Free Trial with a monthly budget alert of EUR 1 (50%, 80% and 100% thresholds). Budget alerts notify; they do not automatically stop spending. Free Trial credits and recurring Free Tier allowances are distinct, and the service may stop when the trial expires unless billing is upgraded.

Request-based billing, zero minimum instances, a low maximum instance setting and regional co-location reduce expected costs. They do not impose an absolute financial cap. Public traffic, WebSocket sessions, instance starts, network transfer and storage can consume billable resources. Cloud Run and Artifact Registry have separate allowances.

Check [Billing Reports](https://console.cloud.google.com/billing) for the current month, across all projects on the billing account. Include Free Tier credits but exclude promotional credits when estimating usage costs without the trial subsidy. Billing data can lag behind usage.

Artifact Registry's pricing page lists a 0.5 GiB-month free storage allowance per billing account. 0.5 GiB is approximately 536.87 MB in decimal units. This conversion is a useful instantaneous repository-size reference, not a billing cap: usage accumulates over time and other repositories share the allowance.

```bash
gcloud artifacts repositories describe "$REPOSITORY" \
  --location="$REGION" --project="$PROJECT_ID"
gcloud artifacts docker images list "$REGISTRY" --include-tags
```

Use the reported **Repository Size** and billing data rather than summing all image sizes, because image layers may be shared. Deleting manifests may not immediately release unreferenced layer storage.

### 11.1 Cleanup policies

The versioned [cleanup policy](../.github/artifact-registry-cleanup.json) defines:

| Policy | Rule |
|---|---|
| `delete-old-versions` | Consider tagged and untagged versions older than one day |
| `keep-deployed` | Preserve versions with tags beginning with `deployed` |

The keep rule takes precedence when both rules match. The retention clock is based on artifact creation age, not time since the last deployment tag was removed. The policy does not retain a fixed number of rollback images and does not limit storage to a maximum size.

Apply policy changes explicitly; the application CI/CD workflow does not provision them:

```bash
gcloud artifacts repositories set-cleanup-policies "$REPOSITORY" \
  --location="$REGION" --project="$PROJECT_ID" \
  --policy=.github/artifact-registry-cleanup.json --dry-run

gcloud artifacts repositories list-cleanup-policies "$REPOSITORY" \
  --location="$REGION" --project="$PROJECT_ID"
```

Enable Artifact Registry Data Write audit logging if necessary to review dry-run results. After a scheduled evaluation:

```bash
gcloud logging read \
  "protoPayload.serviceName=\"artifactregistry.googleapis.com\" AND protoPayload.request.parent=\"projects/${PROJECT_ID}/locations/${REGION}/repositories/${REPOSITORY}/packages/-\" AND protoPayload.request.validateOnly=true" \
  --project="$PROJECT_ID" --freshness=7d --format=json
```

An empty result does not prove the policy is safe: there may be no eligible versions or no completed evaluation. Confirm that the currently serving images are protected, no deployment is in progress, and proposed deletions exclude required manifests and versions before activating the policy.

Only after review, an administrator may apply the same policy with `--no-dry-run` instead of `--dry-run`. Deletions are irreversible. Policy evaluation and layer garbage collection are asynchronous. Reapplying `--dry-run` prevents future policy-driven deletions but cannot restore deleted images.

### 11.2 Recorded storage state

On 6 December 2026, storage increased from 228.368 MB after initial publication to 397.641 MB after the authentication update and 775.105 MB after the first automated deployment and retry. Manual cleanup removed obsolete versions, leaving two tagged images from commit `b79a726...` with listed sizes of approximately 233.98 MB and 233.77 MB. The latest reported repository size was still 775.084 MB immediately after cleanup.

At the documentation baseline, the one-day cleanup policy remains in dry-run mode. Actual storage after garbage collection, effective billing and policy activation remain unverified. No claim of ongoing zero-cost operation is made.

### 11.3 Restricting public access

If public traffic must be stopped, an administrator can remove the public invoker binding:

```bash
gcloud run services remove-iam-policy-binding fraudops-frontend \
  --region="$REGION" --project="$PROJECT_ID" \
  --member=allUsers --role=roles/run.invoker
```

This assumes the service uses IAM-based public access as configured in the reference deployment. Verify that the Invoker IAM check is enabled and anonymous access is rejected. This action does not delete the service or the stored images, and does not by itself stop every possible charge. Review authorised callers, registry storage, billing and any other active resources separately. To decommission the entire environment, review and remove resources explicitly after preserving the code and experimental artifacts; do not delete the project as a routine maintenance action.

## 12. Operational boundaries

- Infrastructure and IAM are manually provisioned; the pipeline updates existing Cloud Run services.
- Cloud smoke tests do not automate the full browser experience or directly test the Streamlit token acquisition path.
- Releases are not atomic, and rollback is manual.
- GitHub Actions use version tags rather than immutable action commit SHAs.
- Both targets share the runtime dependency set and are rebuilt for application-relevant changes.
- No production load testing, custom alerting stack, external uptime monitoring or guaranteed zero-cost hosting has been established.
- The deployment serves frozen experimental analytics rather than live model inference or a real fraud-review queue.

## References

- [Google Cloud Run pricing](https://cloud.google.com/run/pricing)
- [Google Cloud Free Program](https://cloud.google.com/free/docs/free-cloud-features)
- [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)
- [Artifact Registry cleanup policies](https://cloud.google.com/artifact-registry/docs/repositories/cleanup-policy)
- [Cloud Run traffic migration and rollbacks](https://cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)
- [Workload Identity Federation for deployment pipelines](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
