# FraudOps Security

## 1. Scope and trust boundaries

FraudOps is a portfolio-scale research demonstrator for capacity-aware human–AI fraud alert review. It serves frozen experimental results from the FiFAR dataset through a read-only analytics API. It does not process live banking transactions, authenticate real analysts, store customer credentials or operate a production fraud review queue.

The security design separates three concerns: public access to the dashboard, authenticated access to the backend and authorised deployment of application images. It reduces unnecessary privileges and credential exposure without claiming production-grade security or regulatory compliance.

```mermaid
flowchart LR
    U[Public browser] -->|HTTPS| F[Cloud Run frontend]
    F -->|HTTPS with Google ID token| B[Cloud Run backend]
    B --> D[Bundled experimental artifacts]
    M[Cloud Run metadata server] -->|Runtime identity token| F
    G[GitHub Actions] -->|OIDC| W[Workload Identity Federation]
    W -->|Temporary credentials| S[Deployment service account]
    S -->|Push images and update tags| R[Artifact Registry]
    S -->|Update existing services| F
    S -->|Update existing services and authenticated smoke tests| B
    R -->|Image import| F
    R -->|Image import| B
```

The browser is not granted access to the backend identity. The deployment identity is separate from both application identities. Cloud Run and IAM provide the cloud authentication boundary; they do not supply user-level authorisation inside the application.

See [Architecture](ARCHITECTURE.md), [API](API.md) and [Deployment](DEPLOYMENT.md) for complementary details.

## 2. Network access and service-to-service authentication

| Environment | Frontend | Backend | Authentication |
|---|---|---|---|
| Direct local development | Streamlit, port 8501 | Uvicorn, port 8000 (loopback when started as documented) | None |
| Docker Compose | Published on `127.0.0.1:8501` | Port 8000 on the Compose network, not published to the host | None |
| Google Cloud Run | Public HTTPS endpoint | HTTPS endpoint protected by Cloud Run IAM | Google ID token for backend requests |

Both Cloud Run services use `ingress=all` in the reference deployment. The backend is therefore externally reachable at the network level, but anonymous invocation is denied by IAM. It is not a private-network-only service. The frontend is deliberately public, with `roles/run.invoker` granted to `allUsers` on that service. The corresponding public binding must not exist on the backend, and its Invoker IAM check must remain enabled.

### 2.1 Application authentication

[`app.py`](../app.py) reads the following environment variables:

| Variable | Local default | Cloud value |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8000` (Compose overrides it with `http://backend:8000`) | Backend Cloud Run service URL |
| `API_AUTH_MODE` | `none` | `google` |

In Google mode, `get_api_headers()` obtains an ID token through `google.oauth2.id_token.fetch_id_token(Request(), API_BASE_URL)`. In the reference Cloud Run environment, the attached runtime service account supplies the identity through the metadata server. No service account key file is required. The backend service URL is the token audience.

The Streamlit server obtains the token once per script execution and reuses the resulting headers for its HTTPX2 requests:

```http
Authorization: Bearer <GOOGLE_ID_TOKEN>
```

Cloud Run validates the caller and checks its invocation permissions before passing the request to FastAPI. An unsupported authentication mode or token acquisition failure stops the Streamlit script with an error message. HTTP or JSON decoding errors also stop the current script execution. There is no automatic unauthenticated fallback from Google mode.

The API uses `Literal` and Pydantic response models for selected inputs and outputs, but [`api.py`](../api.py) does not implement a separate authentication middleware. Anyone able to reach it directly outside the Cloud Run IAM boundary can use the read-only endpoints without credentials. Local unauthenticated access is intended for development, not public deployment.

Do not change `API_AUTH_MODE` to `none` to bypass a cloud authentication failure. Verify the backend URL, token audience, attached identity and IAM bindings instead.

## 3. IAM and service accounts

The reference deployment uses project `fraudops-portfolio-2026`, region `europe-west1` and three dedicated service accounts. Account names and resource identifiers are configuration, not credentials. The identities and bindings below record the setup performed during deployment; the repository is not an authoritative export of live IAM state.

| Principal | Role | Resource scope | Purpose |
|---|---|---|---|
| `allUsers` | `roles/run.invoker` | `fraudops-frontend` service | Public dashboard access |
| `fraudops-frontend` | `roles/run.invoker` | `fraudops-backend` service | Authenticated API requests |
| `fraudops-backend` | No additional application-specific role required | Bundled local files | Read frozen artifacts without calling Google data services |
| `fraudops-deployer` | `roles/artifactregistry.writer` | `fraudops` repository | Publish and read container images |
| `fraudops-deployer` | `projects/fraudops-portfolio-2026/roles/fraudopsTagManager` | `fraudops` repository | Replace existing deployment tags |
| `fraudops-deployer` | `roles/run.developer` | Each existing Cloud Run service | Update revisions and perform authenticated validation |
| `fraudops-deployer` | `roles/iam.serviceAccountUser` | Each of the two runtime service accounts | Deploy revisions using the assigned runtime identity |
| Federated GitHub principal set | `roles/iam.workloadIdentityUser` | `fraudops-deployer` service account | Obtain temporary deployment credentials |

Service account emails use `<ACCOUNT>@fraudops-portfolio-2026.iam.gserviceaccount.com`.

These are the application-specific bindings established during the project, not an exhaustive list of inherited, administrator or Google-managed service agent permissions. In particular, platform image access and service management also rely on Google-managed identities. The successful cloud validation used the deployer identity, not a separate read-only testing account.

The deployer was not granted a broad project-level Owner, Editor or Artifact Registry Administrator role for this workflow. Resource scoping reduces its reach, but `roles/run.developer` still permits significant changes to the services, and `roles/iam.serviceAccountUser` allows the deployer to run new revisions under the runtime identities. Compromising the deployment workflow could therefore compromise both services. The permissions are not a formally proven minimum set.

### 3.1 Tag replacement permission

During the first automated deployment, the backend update succeeded but moving the existing `deployed` tag failed because the deployer lacked `artifactregistry.tags.delete`. Rather than grant repository administration privileges, a custom project role containing that permission was created and bound only to the FraudOps repository.

The following commands record the administrator action for reproducibility. Do not recreate the role or reapply bindings to an existing environment without first inspecting its current configuration.

```bash
gcloud iam roles create fraudopsTagManager \
  --project="$PROJECT_ID" \
  --title="FraudOps Tag Manager" \
  --description="Allows deployment tag replacement" \
  --permissions="artifactregistry.tags.delete" \
  --stage=GA

gcloud artifacts repositories add-iam-policy-binding "$REPOSITORY" \
  --location="$REGION" --project="$PROJECT_ID" \
  --member="serviceAccount:$DEPLOYER_SA" \
  --role="projects/$PROJECT_ID/roles/fraudopsTagManager"
```

The custom role does not grant deletion of image versions. It does allow deletion of tags throughout the scoped repository, not exclusively `deployed`. Tag integrity is therefore part of the deployment trust boundary. The failed deployment was retried successfully after the permission was added, according to the recorded workflow outcome.

## 4. Workload Identity Federation

The deployment workflow authenticates GitHub Actions to Google Cloud using OIDC and Workload Identity Federation (WIF), rather than a downloaded service account key. The cloud provider checks the token claims before permitting the federated principal to obtain credentials for the deployment identity.

### 4.1 Provider configuration

| Setting | Reference value |
|---|---|
| Google Cloud project number | `282927784351` |
| Pool | `fraudops-github` |
| Provider | `github-provider` |
| Location | `global` |
| Issuer | `https://token.actions.githubusercontent.com` |
| Repository | `martim-q-pfelix23/fraudops-human-ai-review` |
| Repository numeric ID | `1337232329` |
| Repository owner numeric ID | `93527415` |

The configured attribute mapping is:

```text
google.subject=assertion.sub
attribute.repository_id=assertion.repository_id
attribute.repository_owner_id=assertion.repository_owner_id
attribute.ref=assertion.ref
attribute.workflow_ref=assertion.workflow_ref
attribute.event_name=assertion.event_name
```

The provider condition recorded at setup is:

```text
attribute.repository_owner_id == '93527415' &&
attribute.repository_id == '1337232329' &&
attribute.ref == 'refs/heads/main' &&
attribute.workflow_ref == 'martim-q-pfelix23/fraudops-human-ai-review/.github/workflows/ci.yaml@refs/heads/main' &&
(attribute.event_name == 'push' || attribute.event_name == 'workflow_dispatch')
```

The numeric owner and repository identifiers reduce dependence on reusable names. The workflow reference, branch and event checks narrow the accepted executions further. This condition must be reviewed if the repository is transferred, renamed, or the workflow path changes.

The `roles/iam.workloadIdentityUser` binding on the deployer service account uses this principal set:

```text
principalSet://iam.googleapis.com/projects/282927784351/locations/global/workloadIdentityPools/fraudops-github/attribute.repository_id/1337232329
```

The principal-set binding and provider condition work together. Neither the repository ID nor the provider resource path is a password. Restrict additional providers in this pool as well; do not assume that a condition on one provider applies to every provider in the pool.

### 4.2 GitHub Actions credentials

[`.github/workflows/ci.yaml`](../.github/workflows/ci.yaml) uses repository variables `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_REPOSITORY`, `GCP_DEPLOYER_SA` and `GCP_WIF_PROVIDER`. The configuration does not require storing a Google service account JSON key in GitHub Secrets.

The `Cloud Deployment` job alone requests `id-token: write`. This permits requesting a GitHub OIDC token; it does not itself grant Google Cloud access. The workflow uses `google-github-actions/auth@v3` in two separate steps:

| Token | Use | Configuration |
|---|---|---|
| OAuth 2.0 access token | Docker registry login, image push and `gcloud` service/tag operations | Requested lifetime `3600s` |
| Google ID token | Authenticated backend smoke tests | Audience set to the backend service URL; email claim included |

Both authentication steps set `create_credentials_file: false` and `export_environment_variables: false`. The access token is passed to Docker using standard input and to the relevant `gcloud` step via `CLOUDSDK_AUTH_ACCESS_TOKEN`. The ID token is supplied through a step environment variable and sent in the request header. The workflow attempts Docker logout even if a deployment step fails.

These measures reduce credential persistence. Temporary bearer tokens remain sensitive during their validity period; they must never be printed, committed, copied to screenshots or shared. The local administrator account used to provision and inspect resources is distinct from the deployment service account.

## 5. Repository and deployment controls

The workflow sets `contents: read` by default, disables checkout credential persistence, and requires the Python Quality and Docker Integration jobs to succeed before cloud deployment. The deploy job is restricted to `main` pushes or manual dispatch. Pull request runs exercise quality and integration checks without running the cloud deployment job.

The main branch ruleset was configured to require the quality and Docker integration checks before merging. This setting lives in GitHub, not in the workflow file, and should be rechecked before a release. It does not mean that every change has undergone an independent security review.

Deployment planning skips outdated workflow runs and pushes that only change the README, `docs/`, the cleanup policy or the workflow file. Manual dispatch can deploy the current `main` revision. These checks reduce redundant publication; they are not authorisation controls. WIF and IAM enforce the cloud identity restrictions independently.

Third-party Actions are referenced by version tags rather than immutable full commit hashes. The Python lockfile constrains Python dependency resolution but does not pin the entire software supply chain. A future hardening step is to pin Actions and base images by immutable identifiers and adopt an update and vulnerability review process. Commit-SHA image tags improve traceability but are not configured as immutable registry tags. The `deployed` tag is intentionally mutable.

## 6. Container and data controls

The [Dockerfile](../Dockerfile) uses a shared Python 3.12 slim Debian base and separate frontend/backend targets. Both run as `fraudops` (UID 10001) rather than root. Dependencies are installed with `uv sync --locked --no-dev`; the installed application package and environment are prepared during the build. Neither target requires root privileges to serve its application.

The backend image includes the four frozen dashboard artifacts. The frontend image does not copy them and retrieves metrics via HTTP. This reduces data duplication and keeps direct artifact access in the backend. The shared base still includes common source code and dependencies for both services; the images are not minimal per-service builds.

The [`.dockerignore`](../.dockerignore) excludes virtual environments, Git history, local environment files, development files, raw data and processed data outside the dashboard directory. [`.gitignore`](../.gitignore) excludes `.env` and `.env.*`, raw data and most derived data, while retaining the frozen dashboard artifacts. Ignore rules are not secret scanners, do not remove previously tracked files and do not cover every possible credential filename. For example, the Git ignore file does not explicitly exclude `.venv-backup`, although the Docker ignore file matches `.venv*`.

The API returns aggregated experimental metrics and analyst-level evaluation statistics. The public dashboard intentionally makes the selected results accessible to visitors. Backend IAM is a service access control, not a confidentiality guarantee for information returned through the frontend or distributed in the repository. Do not add live transaction data, customer identifiers or confidential analyst records to these artifacts without redesigning the access and data handling model.

Artifact Registry uses Google-managed encryption in the reference environment. Automatic container vulnerability scanning is disabled for cost control. Non-root execution, a lockfile and encryption at rest do not establish that the images are vulnerability-free.

## 7. Verification and operational evidence

The repository contains API contract tests and Docker integration checks. The cloud deployment step additionally checks the following:

| Check | Expected result |
|---|---|
| Public frontend `/_stcore/health` | Successful HTTP response |
| Anonymous backend `/health` | HTTP 401 or 403 |
| Backend `/health` with deployer ID token | HTTP success and `{"status":"ok"}` |
| Backend `/api/v1/scenarios/50/overview` with deployer ID token | 4,457 alerts, 2,026 human reviews and 2,431 AI decisions |

The initial manual cloud setup recorded an anonymous backend rejection (403), authenticated backend access (200), and public dashboard operation in a private browser window. The automated deployment was reported successful after correcting the tag permission. These checks demonstrate selected access and application behaviour at the time of deployment; they are not penetration tests.

The API tests call FastAPI directly through `TestClient`. Docker integration checks use local unauthenticated HTTP. The cloud smoke test uses the deployer ID token, not the frontend runtime token, and does not exercise the complete Streamlit authentication path. There is no dedicated automated test for `get_api_headers()` or token failure cases. The health endpoints are availability checks, not full security or data-integrity checks.

### 7.1 Inspect current IAM state

The following read-only commands are intended for an authorised operator. They do not change resource configuration. Run them using the reference variables from [Deployment](DEPLOYMENT.md).

```bash
for SERVICE in fraudops-frontend fraudops-backend; do
  gcloud run services get-iam-policy "$SERVICE" \
    --region="$REGION" --project="$PROJECT_ID" --format=yaml
  gcloud run services describe "$SERVICE" \
    --region="$REGION" --project="$PROJECT_ID" --format=yaml
done

gcloud artifacts repositories get-iam-policy "$REPOSITORY" \
  --location="$REGION" --project="$PROJECT_ID" --format=yaml

gcloud iam service-accounts get-iam-policy "$DEPLOYER_SA" \
  --project="$PROJECT_ID" --format=yaml

for ACCOUNT in fraudops-frontend fraudops-backend; do
  gcloud iam service-accounts get-iam-policy \
    "${ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project="$PROJECT_ID" --format=yaml
done

gcloud iam workload-identity-pools providers describe github-provider \
  --workload-identity-pool=fraudops-github --location=global \
  --project="$PROJECT_ID" --format=yaml

gcloud iam roles describe fraudopsTagManager \
  --project="$PROJECT_ID" --format=yaml
```

Review inherited project and organisation IAM policies separately; a resource policy alone does not establish effective access. Check that the backend Invoker IAM check is enabled, that no unintended principal can invoke it, and that service identities and provider restrictions match the documented design. Do not publish unreviewed output containing account information or environment configuration.

## 8. Operational risks and future hardening

| Risk or limitation | Current treatment | Further work |
|---|---|---|
| Public dashboard access and abuse | Public access is intentional; instance and concurrency settings limit configured compute capacity | Consider rate limiting, access restriction and abuse controls if public usage increases |
| No end-user identity or RBAC | No real analyst workflow or user-specific data | Introduce user authentication and authorisation before handling confidential records |
| Deployment account compromise | WIF, separate identities, resource-scoped bindings and branch checks | Immutable Action references, narrower custom roles where justified, independent deployment approval |
| Vulnerable dependencies or images | Locked Python dependencies and non-root containers | Dependency review, image scanning, SBOM and provenance/signature verification |
| Token misuse or accidental disclosure | Short-lived tokens, limited step environment and no key files in the workflow | Automated secret detection and targeted authentication tests |
| Incomplete deployment or mutable tag drift | Sequential updates, smoke tests and protected `deployed` tags | Explicit recovery workflow, digest verification and controlled rollback |
| Data exposure | Frozen research artifacts and read-only API | Data classification, retention policy and privacy review before introducing sensitive data |
| Cost and availability risk | Scale-to-zero configuration, budget alerts and registry cleanup policy | Review actual billing and cleanup audit results; apply further restrictions if justified |

Cloud Logging and Monitoring provide basic operational visibility. The cleanup policy remains in dry-run mode at this documentation baseline; effective deletion and final storage usage have not been verified. Budget alerts do not impose an absolute spending cap. There is no confirmed comprehensive security alerting, dedicated security audit, disaster recovery exercise or compliance assessment.

If a credential or deployment identity is suspected to be compromised, an administrator should restrict the affected access, review IAM and audit records, inspect deployed image digests and revisions, and restore trusted configuration before re-enabling deployment. Follow the recovery procedures in [Deployment](DEPLOYMENT.md). No incident-response exercise has been performed as part of this project.

## 9. References

- [Cloud Run service-to-service authentication](https://cloud.google.com/run/docs/authenticating/service-to-service)
- [Cloud Run IAM roles](https://cloud.google.com/run/docs/reference/iam/roles)
- [Workload Identity Federation for deployment pipelines](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
- [Artifact Registry access control](https://cloud.google.com/artifact-registry/docs/access-control)
- [Artifact Registry permissions](https://cloud.google.com/iam/docs/roles-permissions/artifactregistry)
- [Google GitHub Actions authentication](https://github.com/google-github-actions/auth)
- [GitHub Actions secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)
