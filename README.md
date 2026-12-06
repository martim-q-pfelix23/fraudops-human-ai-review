# FraudOps

[![CI](https://github.com/martim-q-pfelix23/fraudops-human-ai-review/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/martim-q-pfelix23/fraudops-human-ai-review/actions/workflows/ci.yaml)

**Capacity-aware Human-AI fraud alert review with analyst-specific routing.**

FraudOps studies when an ML model should resolve a fraud alert, when a case should be deferred to a human analyst, and which analyst should receive it under limited review capacity. It combines LightGBM, uncertainty-based deferral, analyst-specific cost prediction and a capacity-aware allocation heuristic, evaluated on the Financial Fraud Alert Review (FiFAR) dataset.

**[Live dashboard](https://fraudops-frontend-o76epk3gha-ew.a.run.app)** | [Methodology](docs/METHODOLOGY.md) | [Architecture](docs/ARCHITECTURE.md) | [Deployment](docs/DEPLOYMENT.md)

The v2.0 engineering milestone adds a versioned REST API, separate frontend/backend containers, automated CI/CD and authenticated service-to-service communication on Google Cloud Run. The scientific results from v1.0 remain unchanged. The deployed application serves frozen experimental results, not live model inference. The public demonstration is subject to cloud availability and trial limits; local execution remains available independently.

## Key Results

Models were trained on months 3–5, policies developed on month 6 and final evaluation performed on month 7 for FiFAR Team 1 (10 synthetic analysts, 4,457 test alerts). Month 7 was inspected during early AI-baseline development; see [Limitations](docs/LIMITATIONS.md).

| Strategy | Human review rate | Fraud recall | False-positive rate | Avg. decision cost | Cost reduction vs AI |
| --- | ---: | ---: | ---: | ---: | ---: |
| AI Only | 0.0% | 90.2% | 72.0% | 0.05018 | Reference |
| Random Deferral | 90.9% | 89.1% | 45.4% | 0.03905 | 22.2% |
| Uncertainty Deferral | 90.9% | 89.5% | 43.9% | 0.03786 | 24.6% |
| **Smart Analyst Routing** | 90.9% | 87.6% | 26.6% | **0.03247** | **35.3%** |
| Capacity-Aware FraudOps (100%) | 90.9% | 87.5% | 28.7% | 0.03373 | 32.8% |

- Analyst-specific routing achieved the lowest average decision cost among the evaluated strategies, at the expense of lower fraud recall than AI Only.
- Capacity distribution matters as well as total review capacity: the unconstrained router outperformed the 100% scenario because preferred analyst demand shifted between validation and test.
- The cost-sensitive objective and recall are distinct metrics. Cost reductions are in experimental units, not financial savings.

| Capacity scenario | Human reviews | Avg. decision cost | Reduction vs AI |
| --- | ---: | ---: | ---: |
| AI Only | 0 | 0.05018 | Reference |
| 10% | 405 | 0.04791 | 4.5% |
| 25% | 1,013 | 0.04386 | 12.6% |
| 50% | 2,026 | 0.03861 | 23.1% |
| 75% | 3,038 | 0.03538 | 29.5% |
| 100% | 4,051 | 0.03373 | 32.8% |

Capacity percentages scale the validation-derived human review capacity reference, not the total number of test alerts.

## Dashboard

The four frozen dashboard artifacts are included in the repository. No FiFAR download, notebook execution or model training is required to run the application.

### Operations Overview

<p align="center">
  <img src="docs/assets/Dashboard-Overview.png" alt="FraudOps operations overview" width="100%">
</p>

### Analyst Workload

<p align="center">
  <img src="docs/assets/Dashboard-Analyst.png" alt="FraudOps analyst workload dashboard" width="100%">
</p>

### Capacity Scenario

<p align="center">
  <img src="docs/assets/Dashboard-75.png" alt="FraudOps dashboard at 75 percent human capacity" width="100%">
</p>

The dashboard shows operational KPIs, analyst workload and utilisation, strategy comparisons, and the trade-off between human review capacity and decision cost. Selecting a capacity scenario retrieves existing experimental decisions and metrics; it does not rerun training or routing.

## Architecture

```mermaid
flowchart LR
    subgraph Offline[Offline experiments]
        D[FiFAR] --> N[Jupyter notebooks]
        N --> A[Frozen CSV and Parquet artifacts]
    end
    subgraph Runtime[Application runtime]
        U[Dashboard user] --> F[Streamlit frontend]
        F -->|HTTP locally / authenticated HTTPS in Cloud| B[FastAPI backend]
        A --> B
    end
    subgraph Delivery[Cloud delivery]
        G[GitHub Actions] -->|OIDC / WIF| R[Artifact Registry]
        R --> F
        R --> B
    end
```

The offline experiment and runtime are separate: the FastAPI backend reads the bundled artifacts and computes response metrics; the Streamlit frontend consumes the API. In Docker Compose, only the frontend port is exposed to the host. On Google Cloud Run, the frontend is public and the backend requires IAM-authorised invocation using Google ID tokens from the frontend service account.

The images use a shared locked Python 3.12 environment, separate build targets, BuildKit caching, non-root execution and HTTP health checks. Cloud Run services use separate runtime identities, request-based billing and scale-to-zero configuration.

## Quick Start: Docker Compose

Requires Docker and Docker Compose. Clone the repository and run from its root:

```bash
git clone https://github.com/martim-q-pfelix23/fraudops-human-ai-review.git
cd fraudops-human-ai-review
docker compose up --build -d --wait
```

Open <http://localhost:8501>.

```bash
docker compose ps
docker compose logs -f
# Stop and remove the containers:
docker compose down
```

## Local Development

Requires uv and Python 3.12. Install any platform-specific OpenMP dependency described in [Deployment](docs/DEPLOYMENT.md).

```bash
uv sync --locked
uv run --locked uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
uv run --locked streamlit run app.py
```

Dashboard: <http://localhost:8501>. API documentation: <http://127.0.0.1:8000/docs>.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | API availability |
| GET | `/api/v1/scenarios` | Available capacity scenarios |
| GET | `/api/v1/scenarios/{capacity}/overview` | Operational KPIs |
| GET | `/api/v1/scenarios/{capacity}/analysts` | Analyst workload and performance |
| GET | `/api/v1/strategies` | Human-AI strategy comparison |
| GET | `/api/v1/capacity` | Capacity-performance trade-off |

The API uses FastAPI and Pydantic for request and response contracts. The frontend uses HTTPX2. API v1 remains independent of the project release version. See [API documentation](docs/API.md) for examples and authentication details.

## CI/CD and Cloud Deployment

GitHub Actions validates pull requests and main-branch pushes on Ubuntu 24.04 (Linux AMD64).

| Job | Purpose |
| --- | --- |
| Python Quality | Locked dependency installation, Ruff linting and formatting, 28 automated tests |
| Docker Integration | Image builds, Compose health checks and inter-service API smoke tests |
| Cloud Deployment | Eligible main-branch pushes or manual dispatch after CI; image publishing, Cloud Run updates and cloud smoke tests |

The deployment uses GitHub OIDC and Google Cloud Workload Identity Federation instead of long-lived service-account keys. Images are tagged by commit SHA, with a `deployed` tag used to identify current versions. Documentation-only and selected configuration-only pushes skip image publication. The pipeline does not implement atomic cross-service deployment or automatic rollback.

Cloud Logging and Monitoring provide platform logs and metrics; startup and liveness probes are configured. The Artifact Registry retention policy is configured for one day in dry-run mode as of the documentation baseline on 6 December 2026. Post-cleanup storage and automatic deletion remain operational follow-ups, and zero-cost hosting is not established. See [Deployment](docs/DEPLOYMENT.md) and [Security](docs/SECURITY.md).

## Reproducing the Experiments

Raw FiFAR data is not redistributed. Download the dataset from [Figshare](https://doi.org/10.6084/m9.figshare.28351172), and extract it under `data/raw/FiFAR/` with `alert_data/`, `synthetic_experts/` and `testbed/` subdirectories.

```bash
uv sync --locked
uv run --locked jupyter lab
```

Run the notebooks in order (01–06). The final notebook exports the frozen dashboard artifacts.

### Experimental design

- Training: months 3–5 (20,765 alerts); validation: month 6 (5,400); final test: month 7 (4,457).
- LightGBM fraud classifier with 30 predictive features; upstream `model_score` retained; constant `device_fraud_count` excluded; validation-selected threshold approximately 0.0605.
- AI Only, Random Deferral, Uncertainty Deferral, Smart Analyst Routing and Capacity-Aware FraudOps compared using asymmetric decision cost: $C = 0.057\,FP + 1.0\,FN$.
- Capacity allocation reserves preferred analyst assignments before assigning overflow to the next-lowest predicted-cost analyst with capacity. Cases outside the review budget retain the AI decision.
- Future expert predictions are used only after analyst selection to simulate decisions, not as routing inputs. Future error probabilities and synthetic expert generation parameters are excluded from routing.

See [Methodology](docs/METHODOLOGY.md) for the full protocol and [Limitations](docs/LIMITATIONS.md) for its evaluation boundaries.

## Repository Structure

```text
fraudops-human-ai-review/
├── .github/
│   ├── workflows/ci.yaml
│   └── artifact-registry-cleanup.json
├── app.py                       # Streamlit frontend
├── api.py                       # FastAPI backend
├── Dockerfile
├── compose.yaml
├── .dockerignore
├── data/processed/dashboard/    # frozen runtime artifacts
├── docs/                        # technical documentation and screenshots
├── notebooks/                   # six experimental notebooks
├── src/fraudops/                # routing, capacity, evaluation and dashboard logic
├── tests/
├── pyproject.toml
└── uv.lock
```

## Quality Checks

```bash
uv run --locked ruff check src tests app.py api.py
uv run --locked ruff format --check src tests app.py api.py
uv run --locked python -m pytest -q
```

The 28 automated tests cover experimental logic, capacity constraints, dashboard artifacts, API contracts and invalid inputs. The integration workflow checks container health and frontend-to-backend communication. These checks are not a load test or a complete security assessment.

## Limitations

FiFAR Team 1 uses synthetic analysts and the experiment starts with alerts from an upstream model. Capacity scenarios are derived from the validation reference mix; the allocation method is a greedy heuristic, not a global optimiser. The final test period was inspected during early AI-baseline work. Multi-team evaluation and fairness analysis are outside the evaluated scope.

The cloud application displays offline experimental results. It has no live inference, live bank-data ingestion, real analyst queue or individual dashboard-user authentication. Production availability, security certification and guaranteed zero-cost hosting are outside the release scope.

## Documentation

| Document | Contents |
| --- | --- |
| [Project Scope](docs/PROJECT_SCOPE.md) | Research questions, scope and release criteria |
| [Methodology](docs/METHODOLOGY.md) | Experimental protocol and results |
| [Architecture](docs/ARCHITECTURE.md) | Offline and runtime architecture |
| [API](docs/API.md) | REST contract and examples |
| [Deployment](docs/DEPLOYMENT.md) | Local and cloud runbook, recovery and cost controls |
| [Security](docs/SECURITY.md) | IAM, authentication and operational risks |
| [Limitations](docs/LIMITATIONS.md) | Scientific and engineering limitations |
| [Roadmap](docs/ROADMAP.md) | Development history and optional extensions |

## Dataset Attribution

FraudOps is an independent portfolio project based on FiFAR. The raw dataset and accompanying research were created by Alves et al.

> Alves, J. V., Leitão, D., Jesus, S. et al. **A benchmarking framework and dataset for learning to defer in human-AI decision-making.** Scientific Data 12, 506 (2025). https://doi.org/10.1038/s41597-025-04664-y

Dataset: https://doi.org/10.6084/m9.figshare.28351172
