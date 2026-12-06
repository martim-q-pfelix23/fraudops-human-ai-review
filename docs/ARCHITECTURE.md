# FraudOps Architecture

## Overview

FraudOps separates **experimental computation**, **reusable decision logic**, **analytics serving**, and **product presentation**.

The v1.0 experimental system studies cost-sensitive human–AI fraud alert review and analyst allocation using FiFAR. The v2.0 engineering extension exposes the frozen experimental results through a FastAPI backend and a Streamlit frontend, with containerised local execution and automated cloud deployment.

The deployed application is a read-only experimental analytics demonstrator. It does not retrain models, perform live fraud inference, receive new banking alerts, or assign cases to real analysts.

```mermaid
flowchart TD
    F[FiFAR dataset] --> N[Experimental notebooks]
    L[Reusable evaluation, routing and capacity logic] --> N
    N --> A[Frozen final-test artifacts]
    A --> D[Dashboard analytics module]
    D --> B[FastAPI backend]
    B -->|JSON over HTTP| S[Streamlit frontend]
    S --> U[Dashboard user]
```

## 1. Experimental Layer

### `notebooks/`

The six notebooks remain the experimental record rather than becoming thin wrappers around a hidden pipeline. They contain:

- data loading and chronological train, validation and test splits;
- feature preparation, model configuration and validation;
- construction of AI-only and human–AI baselines;
- cost-sensitive analyst routing and capacity-scarcity experiments;
- final evaluation, result tables, visualisations and interpretation.

Reusable mechanics are imported from `src/fraudops/` to avoid duplication. The final evaluation notebook, `06_final_experimental_evaluation.ipynb`, exports the frozen dashboard artifacts.

### `src/fraudops/evaluation.py`

Contains reusable cost-sensitive binary-decision evaluation:

- per-case decision cost;
- confusion-matrix metrics;
- aggregate asymmetric decision cost.

### `src/fraudops/routing.py`

Contains analyst-routing mechanics:

- train one historical decision-cost model per analyst;
- predict case-analyst decision costs;
- select the minimum predicted-cost analyst.

The module is deliberately agnostic to train, validation and test months and to a particular FiFAR team.

### `src/fraudops/capacity.py`

Contains reusable resource-allocation logic:

- convert analyst capacity shares into integer slot counts;
- enforce analyst-specific capacities;
- reserve preferred assignments before fallback routing;
- select next-best analysts when preferred capacity is unavailable;
- retain the AI decision for alerts outside the human-review budget.

## 2. Experimental Decision Flow

The capacity-aware policy first selects alerts for human review according to their distance from the frozen AI decision threshold and the total available human capacity. For those alerts, the router estimates decision costs for the analysts in the team.

Allocation then proceeds in two stages across the selected alerts: preferred assignments are reserved first, and only afterwards are overflow cases routed to the next-lowest predicted-cost analyst with remaining capacity. Alerts outside the selected review budget retain the AI decision.

```mermaid
flowchart TD
    A[FiFAR alerts] --> B[LightGBM fraud probabilities and AI decisions]
    B --> C[Rank alerts by distance to frozen AI threshold]
    C --> D{Selected within human-review budget?}
    D -->|No| E[Retain AI decision]
    D -->|Yes| F[Estimate and rank analyst decision costs]
    F --> G[Stage 1: reserve preferred assignments across selected alerts]
    G --> H{Preferred assignment reserved?}
    H -->|Yes| I[Assigned analyst]
    H -->|No| J[Stage 2: route overflow to next-best available analyst]
    J --> I
    I --> K[Query assigned analyst's simulated decision]
    K --> L[Final system decision]
    E --> L
    L --> M[Cost-sensitive evaluation]
    M --> N[Export frozen artifacts]
```

The flow represents an offline experiment, not a live request path through FastAPI. Future expert predictions are queried only after analyst selection to simulate the realised decision. The complete experimental protocol and leakage policy are described in [METHODOLOGY.md](METHODOLOGY.md).

## 3. Data and Analytics Layer

### `data/processed/dashboard/`

Contains the versioned, frozen derived artifacts required by the deployed application:

| Artifact | Responsibility |
| --- | --- |
| `final_strategy_results.csv` | Final-test comparison of human–AI review strategies |
| `capacity_results.csv` | Aggregate metrics for AI Only and the capacity scenarios |
| `analyst_capacities.csv` | Analyst-specific capacity limits for each scenario |
| `test_decisions.parquet` | Case-level experimental decisions, assignments and outcomes |

The raw FiFAR dataset is not redistributed in Git and is not required by the deployed services. Only the backend container includes the dashboard data files.

### `src/fraudops/dashboard.py`

Provides the reusable analytics functions consumed by FastAPI:

| Function | Responsibility |
| --- | --- |
| `calculate_overview` | Compute operational KPIs and compare decision cost against AI Only |
| `calculate_analyst_workload` | Aggregate analyst workload, performance, capacity utilisation and fraud recall |
| `calculate_strategy_comparison` | Return strategy metrics and identify the strategy with the lowest average cost |
| `calculate_capacity_comparison` | Return the ordered capacity-performance comparison |

The module reads the relevant CSV and Parquet artifacts and uses pandas to derive the API responses. No model training or inference takes place in these functions. Data is read from the bundled files rather than from a database or an external data service.

## 4. Application Layer

### `api.py` — FastAPI backend

The backend exposes read-only REST endpoints for the experimental analytics. Pydantic response models define the analytics response schemas, and capacity path parameters are restricted to `10`, `25`, `50`, `75` and `100`.

| Method | Endpoint | Responsibility |
| --- | --- | --- |
| GET | `/health` | Basic application health |
| GET | `/api/v1/scenarios` | Available human-capacity scenarios |
| GET | `/api/v1/scenarios/{capacity}/overview` | Operations KPIs |
| GET | `/api/v1/scenarios/{capacity}/analysts` | Analyst workload and performance |
| GET | `/api/v1/strategies` | Strategy comparison |
| GET | `/api/v1/capacity` | Capacity-performance comparison |

Uvicorn serves the API on port `8000`. The `/api/v1` prefix identifies the API contract independently of the overall project release version.

### `app.py` — Streamlit frontend

The frontend is responsible for presentation and user interaction:

- capacity-scenario selection;
- operations KPIs;
- analyst workload and performance;
- human-review distribution;
- strategy and capacity-performance visualisations.

Streamlit retrieves analytics through server-side HTTP requests using HTTPX2. It does not read the experimental artifact files directly. The browser communicates with Streamlit, and Streamlit communicates with FastAPI; the browser does not need direct access to the backend.

The frontend displays an error and stops the current script execution if authentication or an API request fails. It uses a 30-second HTTP request timeout.

### Environment configuration

| Environment | `API_BASE_URL` | `API_AUTH_MODE` |
| --- | --- | --- |
| Local development | `http://127.0.0.1:8000` | `none` (default) |
| Docker Compose | `http://backend:8000` | `none` (default) |
| Google Cloud Run | Backend service HTTPS URL | `google` |

In Google authentication mode, the frontend obtains an ID token through `google-auth`, using the backend service URL as the audience. The token is obtained once per Streamlit script execution and reused for its API requests.

## 5. Container Architecture

`Dockerfile` defines a shared `base` stage and two separate build targets, `backend` and `frontend`.

The shared base uses Python 3.12 on Debian Bookworm Slim, uv for locked dependency installation, `libgomp1` for the LightGBM runtime, BuildKit cache mounts and non-root execution (UID `10001`). The installed Python package and runtime dependencies are shared between the two targets; the images are not independently dependency-minimised.

The backend target adds `api.py` and the four frozen artifacts. The frontend target adds `app.py` without the artifact files. Development dependencies are excluded from both images.

| Target | Process | Container port | Docker health endpoint |
| --- | --- | --- | --- |
| `backend` | Uvicorn / FastAPI | 8000 | `/health` |
| `frontend` | Streamlit | 8501 | `/_stcore/health` |

### Local orchestration

`compose.yaml` defines two services on the default Compose network. Only the frontend port is published to the host, bound to `127.0.0.1:8501`. The backend is accessible from the frontend through Docker DNS at `http://backend:8000`; its port is not published to the host.

```mermaid
flowchart LR
    U[Local browser] -->|localhost:8501| F[Frontend container]
    subgraph C[Docker Compose network]
        F -->|HTTP backend:8000| B[Backend container]
        B --> A[(Frozen artifacts)]
    end
```

Compose waits for the backend health check before starting the frontend. The frontend and backend can also be started separately without Docker for local development.

Local development has been validated on Apple Silicon (ARM64), while the GitHub Actions runner and Cloud Run deployment use Linux AMD64.

## 6. Cloud Architecture

The application is deployed as two Google Cloud Run services in `europe-west1` (Belgium). Container images are stored in the regional Artifact Registry repository `fraudops`.

```mermaid
flowchart TD
    U[Dashboard user] -->|Public HTTPS and WebSocket| F[Cloud Run: fraudops-frontend]
    subgraph G[Google Cloud - europe-west1]
        F -->|Authenticated HTTPS with ID token| B[Cloud Run: fraudops-backend]
        M[Cloud Run metadata server] -->|Temporary identity token| F
        B --> A[(Bundled CSV and Parquet artifacts)]
        R[Artifact Registry] -.->|Frontend image| F
        R -.->|Backend image| B
        F -.-> O[Cloud Logging and Monitoring]
        B -.-> O
    end
    H[GitHub Actions] -->|OIDC via Workload Identity Federation| W[Deployment service account]
    W -->|Publish images| R
    W -->|Update existing service| F
    W -->|Update existing service| B
```

The frontend is publicly accessible. The backend has an HTTPS endpoint but requires Cloud Run IAM authentication and authorisation; it is not publicly invokable. The services use separate runtime service accounts.

### Deployment configuration

The following settings describe the manually provisioned Cloud Run services. They are operational configuration, not infrastructure automatically provisioned by this repository.

| Setting | Frontend | Backend |
| --- | --- | --- |
| Service | `fraudops-frontend` | `fraudops-backend` |
| CPU | 1 vCPU | 1 vCPU |
| Memory | 512 MiB | 512 MiB |
| Minimum instances | 0 | 0 |
| Maximum instances | 1 | 1 |
| Maximum request concurrency | 10 | 10 |
| Request timeout | 900 seconds | 60 seconds |
| Container port | 8501 | 8000 |
| Billing mode | Request-based | Request-based |
| Startup CPU boost | Disabled | Disabled |
| Ingress | All | All |
| Anonymous invocation | Allowed | Denied |

The longer frontend timeout accommodates Streamlit's WebSocket connections. Scale-to-zero reduces idle compute usage but may introduce cold-start latency. Open WebSocket connections can keep frontend instances active and generate billable usage.

### Service identity

The frontend runtime service account, `fraudops-frontend`, has `roles/run.invoker` on the backend service. Google Auth obtains a short-lived identity token from the Cloud Run environment; the frontend sends it in the `Authorization: Bearer` header. The platform validates the request before forwarding it to FastAPI.

The backend runtime service account, `fraudops-backend`, does not require additional application-level Google Cloud permissions for reading its bundled artifacts. The deployment identity, `fraudops-deployer`, is separate from both runtime identities.

The service-to-service identity is not an end-user identity. The public dashboard does not implement end-user login, per-user authorisation or a live analyst workflow.

## 7. Continuous Integration and Deployment

`.github/workflows/ci.yaml` defines three sequential jobs on Ubuntu 24.04 runners.

```mermaid
flowchart TD
    P[Pull request or main push or manual run] --> Q[Python Quality: uv, Ruff, Pytest]
    Q --> D[Docker Integration: build, health and HTTP checks]
    D --> C{Eligible main-branch deployment?}
    C -->|No| S[No cloud deployment]
    C -->|Yes| B[Build and verify Linux AMD64 images]
    B --> W[Authenticate using GitHub OIDC and Google WIF]
    W --> R[Publish commit-tagged images]
    R --> A[Update backend and move deployed tag]
    A --> F[Update frontend and move deployed tag]
    F --> T[Cloud smoke tests]
```

- **Python Quality:** installs locked dependencies, checks Ruff linting and formatting, and executes the automated test suite.
- **Docker Integration:** builds both images, starts Compose services, checks frontend health and validates backend communication from the frontend container.
- **Cloud Deployment:** runs only after both CI jobs succeed and only for eligible pushes or manual workflow runs on `main`. It skips obsolete commits and pushes that change only the excluded documentation and maintenance paths defined in the workflow.

The deployment job builds both images, tags them with the full Git commit SHA, obtains short-lived Google credentials through Workload Identity Federation (WIF), pushes the images, and updates the existing Cloud Run services. The `deployed` tag is moved after each successful service update. Deployment concurrency is restricted to avoid simultaneous updates to the same services.

The WIF provider is restricted to the configured GitHub repository, repository owner, `main` branch, `ci.yaml` workflow and permitted events. No long-lived service account key is stored in the repository. The deployment account has resource-scoped permissions for the registry, the two Cloud Run services and their runtime identities, including a custom permission for replacing registry tags.

Post-deployment checks validate public frontend health, rejection of anonymous backend requests, authenticated backend health and selected frozen 50% scenario metrics. These checks do not exercise the complete browser interface or the frontend's Google authentication code directly.

Cloud Run retains revisions, allowing traffic to be redirected to an available previous revision. The pipeline does not implement an atomic two-service rollout or automatic rollback after failed smoke tests.

## 8. Observability and Resource Management

Cloud Run provides native request logs, container logs and service metrics through Cloud Logging and Cloud Monitoring. Both services have explicitly configured HTTP startup and liveness probes, using `/health` for the backend and `/_stcore/health` for the frontend.

The probes check the corresponding application process; they do not establish end-to-end availability of the entire system. In particular, frontend health does not depend on backend health.

Resource management uses zero minimum instances, restricted instance counts, billing alerts and Artifact Registry retention policies. `.github/artifact-registry-cleanup.json` defines deletion candidates older than 24 hours and a keep rule for tags beginning with `deployed`. At the time of this documentation update, the policy is in dry-run mode; automatic deletion has not yet been validated or enabled.

The cloud configuration is intended for a low-traffic portfolio demonstration. Free-tier usage and billing alerts are not absolute spending limits. Actual storage after garbage collection and ongoing billing must be checked separately.

## 9. Reproducibility Boundary

There are two intended usage modes.

### Dashboard demonstration

No raw dataset, model training or notebook execution is required. The versioned derived artifacts, backend and frontend are sufficient. Docker Compose provides the recommended local demonstration environment; Cloud Run provides the hosted demonstration.

### Full experiment reproduction

The user must separately download FiFAR and place it under `data/raw/FiFAR/`. The notebooks can then be executed in numerical order using the locked development environment. The final notebook regenerates the dashboard artifacts.

This separation preserves the scientific experiment while making the application independently runnable. Changes to deployment infrastructure do not, by themselves, change the frozen experimental results.

See [METHODOLOGY.md](METHODOLOGY.md) for the experimental protocol and [LIMITATIONS.md](LIMITATIONS.md) for the scientific and engineering boundaries.
