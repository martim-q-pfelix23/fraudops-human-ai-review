# FraudOps

![CI](https://github.com/martim-q-pfelix23/fraudops-human-ai-review/actions/workflows/ci.yaml/badge.svg)

**Capacity-aware Human-AI fraud alert review with analyst-specific routing.**

FraudOps studies a practical fraud-operations question: **when should an alert be resolved by an ML model, when should it be deferred to a human analyst, and which analyst should receive it when human capacity is limited?**

The project is built on the 2025 version of the **Financial Fraud Alert Review (FiFAR)** dataset. It combines a fraud classifier, uncertainty-based deferral, analyst-specific cost models, and a capacity-aware allocator, then evaluates the full system on a future temporal test period.

> **v1.0 scope:** FiFAR Team 1 (10 synthetic analysts), temporal evaluation, frozen dashboard artifacts, and a local Streamlit demonstration. Multi-team evaluation, fairness analysis, advanced Learning-to-Defer methods, and cloud deployment are intentionally left as post-v1.0 extensions.

## Key Results

Final evaluation is performed on **month 7** after training on months 3–5 and developing policies on month 6.

| Strategy | Human review rate | Fraud recall | False-positive rate | Avg. decision cost | Cost reduction vs AI |
| --- | ---: | ---: | ---: | ---: | ---: |
| AI Only | 0.0% | 90.2% | 72.0% | 0.05018 | — |
| Random Deferral | 90.9% | 89.1% | 45.4% | 0.03905 | 22.2% |
| Uncertainty Deferral | 90.9% | 89.5% | 43.9% | 0.03786 | 24.6% |
| **Smart Analyst Routing** | 90.9% | 87.6% | 26.6% | **0.03247** | **35.3%** |
| Capacity-Aware FraudOps (100%) | 90.9% | 87.5% | 28.7% | 0.03373 | 32.8% |

The main conclusions are:

1. **Human-AI collaboration improves the cost-sensitive fraud-review objective.**
2. **Analyst selection matters:** case-specific routing improves over random analyst assignment.
3. **Capacity distribution matters as well as total capacity:** the unconstrained router outperforms the 100% capacity scenario because preferred analyst demand shifts between validation and test.

At lower capacity levels, average test decision cost changes monotonically:

| Capacity scenario | Human reviews | Avg. decision cost |
| --- | ---: | ---: |
| AI Only | 0 | 0.05018 |
| 10% | 405 | 0.04791 |
| 25% | 1,013 | 0.04386 |
| 50% | 2,026 | 0.03861 |
| 75% | 3,038 | 0.03538 |
| 100% | 4,051 | 0.03373 |

## Dashboard

The repository includes frozen final-test artifacts, so the dashboard can be run **without downloading FiFAR or rerunning the notebooks**.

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

The dashboard provides:

- operations KPIs: AI decisions, human reviews, frauds detected/missed, false positives and decision cost;
- analyst workload, capacity, utilisation and performance;
- final strategy comparison;
- the human-capacity / decision-cost trade-off.

The v1.0 dashboard evaluates **FiFAR Team 1**, which contains 10 analysts drawn from the 50-expert FiFAR population.

## How FraudOps Works

```mermaid
flowchart LR
    A[FiFAR fraud alerts] --> B[LightGBM fraud reviewer]
    B --> C{Human review selected?}
    C -- No --> D[AI decision]
    C -- Yes --> E[Smart Cost Router]
    H[Historical analyst decisions] --> E
    E --> F[Rank analysts by predicted decision cost]
    F --> G{Preferred analyst has capacity?}
    G -- Yes --> I[Preferred human analyst]
    G -- No --> J[Next-best available analyst]
    J --> K{Any human capacity left?}
    K -- No --> D
    K -- Yes --> I
    D --> L[Final decision]
    I --> L
    L --> M[Cost-sensitive evaluation]
```

The operational objective uses the FiFAR asymmetric cost function:


$C = 0.057\,FP + 1.0\,FN$

False negatives are therefore much more expensive than false positives.

## Quick Start — Docker Compose

The recommended way to run FraudOps is through Docker Compose, which manages both the Streamlit frontend and the FastAPI backend.

### Requirements

- Docker
- Docker Compose

### Build and start

```bash
docker compose up --build -d --wait
```

Access the dashboard at http://localhost:8501.

### Monitor services

```bash
docker compose ps
docker compose logs -f
docker compose images
```

### Stop and remove containers

```bash
docker compose down
```

### Container architecture

- Multi-stage Dockerfile with separate frontend and backend build targets.
- Shared Python 3.12 environment with locked dependencies managed through uv.
- BuildKit cache mounts and dependency-layer caching.
- Non-root execution for both services.
- Automated HTTP health checks.
- Internal Docker networking and DNS-based service discovery.
- Health-based service startup order.
- Backend configuration through environment variables.
- Experimental data artifacts stored exclusively in the backend image.

## Local Development

For development without Docker, install the locked Python environment:

```bash
uv sync --locked
```

Start the backend:

```bash
uv run --locked uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

In a separate terminal, start the frontend:

```bash
uv run --locked streamlit run app.py
```

- Dashboard: http://localhost:8501
- API documentation: http://127.0.0.1:8000/docs
- OpenAPI specification: http://127.0.0.1:8000/openapi.json

## REST API

The FastAPI backend exposes operational metrics and precomputed experimental results through versioned REST endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API availability |
| GET | `/api/v1/scenarios` | Available capacity scenarios |
| GET | `/api/v1/scenarios/{capacity}/overview` | Operational KPIs |
| GET | `/api/v1/scenarios/{capacity}/analysts` | Analyst workload and performance |
| GET | `/api/v1/strategies` | Human-AI strategy comparison |
| GET | `/api/v1/capacity` | Capacity-performance trade-off |

Response schemas and capacity parameters are validated through Pydantic.

The frontend consumes the API through HTTP requests and handles backend connection failures.

The API serves experimental analytics rather than real-time model inference.

## Reproducing the Experiments

The raw FiFAR dataset is **not redistributed in this repository**.

Download the current Financial Fraud Alert Review Dataset from Figshare:

- Dataset DOI: https://doi.org/10.6084/m9.figshare.28351172
- Scientific Data paper: https://doi.org/10.1038/s41597-025-04664-y

Extract it so that the repository contains:

```text
data/
└── raw/
    └── FiFAR/
        ├── alert_data/
        ├── synthetic_experts/
        └── testbed/
```

Then install the development environment and open JupyterLab:

```bash
uv sync --frozen
uv run jupyter lab
```

Run the notebooks in order:

```text
01_fifar_data_understanding.ipynb
02_ai_model_baseline.ipynb
03_human_ai_baselines.ipynb
04_smart_analyst_routing.ipynb
05_capacity_aware_fraudops.ipynb
06_final_experimental_evaluation.ipynb
```

The final notebook also exports the frozen dashboard artifacts.

## Experimental Design

### Temporal split

- **Train:** months 3–5 — 20,765 alerts
- **Validation:** month 6 — 5,400 alerts
- **Final test:** month 7 — 4,457 alerts

### AI reviewer

- LightGBM classifier
- 30 predictive features
- upstream `model_score` retained because it is available when an alert reaches FraudOps
- `device_fraud_count` excluded because it is constant
- validation-selected threshold: approximately **0.0605**

### Human-AI policies

- **AI Only** — no human review
- **Random Deferral** — random alerts and random Team 1 analysts
- **Uncertainty Deferral** — alerts closest to the frozen AI threshold, random analyst
- **Smart Analyst Routing** — per-analyst cost regressors estimate the expected decision cost for each deferred alert
- **Capacity-Aware FraudOps** — prioritised alerts are routed to their preferred available analyst, with next-best fallback and AI fallback when human capacity is exhausted

See [Methodology](docs/METHODOLOGY.md) for the full experimental protocol.

## Repository Structure

```text
fraudops-human-ai-review/
├── app.py
├── api.py
├── Dockerfile
├── .dockerignore
├── data/
│   └── processed/
│       └── dashboard/         # frozen artifacts required by the app
├── docs/
│   ├── assets/
│   ├── ARCHITECTURE.md
│   ├── LIMITATIONS.md
│   ├── METHODOLOGY.md
│   ├── PROJECT_SCOPE.md
│   └── ROADMAP.md
├── notebooks/
│   ├── 01_fifar_data_understanding.ipynb
│   ├── 02_ai_model_baseline.ipynb
│   ├── 03_human_ai_baselines.ipynb
│   ├── 04_smart_analyst_routing.ipynb
│   ├── 05_capacity_aware_fraudops.ipynb
│   └── 06_final_experimental_evaluation.ipynb
├── src/
│   └── fraudops/
|       ├── dashboard.py
│       ├── capacity.py
│       ├── evaluation.py
│       └── routing.py
├── tests/
│   ├── test_api.py
│   ├── test_capacity.py
│   ├── test_dashboard_artifacts.py
│   ├── test_evaluation.py
│   └── test_routing.py
├── pyproject.toml
└── uv.lock
```

## Quality Checks

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check src tests app.py api.py
uv run --locked ruff format --check src tests app.py api.py
```

The project includes 28 automated tests covering the core experimental logic, API response validation, invalid input handling, analyst capacity constraints and cross-endpoint consistency.

## Continuous Integration

FraudOps uses GitHub Actions to automatically validate code changes through two sequential jobs:

| Job | Validation |
|---|---|
| Python Quality | Locked dependency installation, Ruff linting, formatting and 28 automated tests |
| Docker Integration | Container image builds, Docker Compose configuration, health checks and inter-service HTTP communication |

The pipeline runs on Ubuntu 24.04 (Linux AMD64) for pull requests targeting `main` and pushes to `main`.

Local development has also been validated on Apple Silicon (ARM64).

The workflow is defined in `.github/workflows/ci.yaml`.

## Leakage Policy

FraudOps distinguishes between information available at decision time and oracle information available only for simulation/evaluation.

**Allowed for routing:**

- alert features;
- upstream `model_score`;
- historical analyst assignments and decisions;
- analyst capacities.

**Not allowed as routing inputs:**

- future expert predictions;
- future analyst error probabilities;
- synthetic expert generation parameters.

Future expert predictions are queried **only after an analyst has been selected** to simulate the decision that analyst would have made.

## Limitations

The most important limitations are documented in [docs/LIMITATIONS.md](docs/LIMITATIONS.md). In particular:

- v1.0 evaluates only FiFAR Team 1;
- analysts are synthetic rather than real fraud investigators;
- the project starts from applications already flagged by an upstream alert model;
- the capacity allocator is a transparent heuristic rather than a globally optimal assignment solver;
- capacity-scarcity scenarios are derived project scenarios rather than the full FiFAR benchmark suite;
- month 7 was inspected during early AI-baseline development, so it is not a perfectly untouched test set, although Human-AI routing and capacity policies were developed without test outcomes.

## Documentation

- [Project Scope](docs/PROJECT_SCOPE.md)
- [Roadmap](docs/ROADMAP.md)
- [Methodology](docs/METHODOLOGY.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Limitations](docs/LIMITATIONS.md)
- [v1.0 Release Checklist](docs/RELEASE_CHECKLIST.md)

## Planned Extensions

Post-v1.0 work is deliberately separated from the core project:

- **Multi-Team Evaluation** — repeat routing/capacity experiments across additional FiFAR teams and add team selection to the dashboard;
- **Fairness Analysis** — study demographic disparities introduced or mitigated by Human-AI routing;
- **Advanced Learning to Defer** — compare against a more advanced L2D approach;


## Dataset Attribution

FraudOps is an independent portfolio project built using FiFAR. The FiFAR dataset and accompanying research were created by Alves et al. and are not included in this repository.

> Alves, J. V., Leitão, D., Jesus, S. et al. **A benchmarking framework and dataset for learning to defer in human-AI decision-making.** Scientific Data 12, 506 (2025). https://doi.org/10.1038/s41597-025-04664-y

Dataset: https://doi.org/10.6084/m9.figshare.28351172

## Status

**FraudOps v2.0 — Containerised frontend/backend architecture operational locally. Continuous integration and cloud deployment pending.**
