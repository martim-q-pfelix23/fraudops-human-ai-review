# FraudOps: Project Scope

## Project Overview

**FraudOps** is a capacity-aware Human-AI fraud alert review system built using the Financial Fraud Alert Review (FiFAR) dataset.

The project studies how machine learning models and synthetic fraud analysts can collaborate when reviewing suspicious bank account applications under limited human review capacity.

The experimental system determines:

1. whether a fraud alert should be resolved automatically by an ML model or deferred to a human analyst;
2. which analyst should review the alert when human intervention is preferred;
3. how to allocate alerts while respecting analyst capacity constraints.

The project has two distinct scopes:

- **v1.0: experimental system.** Data preparation, fraud classification, Human-AI decision policies, capacity-aware allocation, temporal evaluation and an interactive dashboard.
- **v2.0: engineering extension.** A separate REST API and frontend, containerised execution, automated testing and deployment, and a cloud-hosted demonstration of the existing experimental results.

The engineering extension does not introduce a new experimental method or claim an improvement in the underlying fraud-review policies. The deployed application serves precomputed results rather than performing live fraud inference or operational analyst assignment.

## Problem Statement

Given a set of bank account applications previously flagged as suspicious, develop a Human-AI decision policy that determines whether each alert should be:

- resolved automatically by a machine learning model; or
- deferred to a specific fraud analyst.

The objective is to minimise the total cost of fraud decisions while respecting limited analyst capacity.

For an alert $x_i$, the decision policy selects:

$$
d(x_i) \in \{M, E_1, E_2, \dots, E_K\}
$$

where $M$ represents the ML model and $E_j$ represents fraud analyst $j$.

Each analyst has limited capacity:

$$
\sum_i \mathbb{1}[d(x_i)=E_j] \leq C_j
$$

where $C_j$ is the capacity of analyst $j$.

The experimental objective is the asymmetric FiFAR decision cost, not a measure of realised monetary savings. See [Methodology](METHODOLOGY.md) for the cost function and evaluation protocol.

## Research Questions

### RQ1: Does Human-AI collaboration improve fraud alert review?

Compare an AI-only system against systems that defer selected alerts to fraud analysts.

### RQ2: Does analyst selection matter?

Determine whether intelligently assigning alerts to specific analysts performs better than assigning alerts without considering analyst expertise.

### RQ3: How does limited analyst capacity affect performance?

Study the trade-off between available human review capacity and fraud decision quality.

These questions remain unchanged in the engineering extension. The cloud deployment is not an additional experiment answering these research questions.

## Core Scientific Scope (v1.0)

### 1. Data Understanding and Preparation

- Inspect the 2025 FiFAR dataset, including alert features, labels, upstream model scores, synthetic expert predictions and capacity configurations.
- Perform focused exploratory data analysis of the alert population, class imbalance and temporal structure.
- Use FiFAR Team 1, comprising 10 synthetic analysts from the 50-expert population.
- Maintain reproducible data preparation and distinguish decision-time features from oracle or post-decision information.
- Use months 3–5 for training, month 6 for validation and month 7 for final evaluation.

Month 7 was inspected during early AI-baseline development. The final Human-AI policies were developed without test outcomes, but the test period should not be described as perfectly untouched. See [Limitations](LIMITATIONS.md).

### 2. AI Fraud Model

Develop an ML reviewer that estimates:

$$
P(Y=\text{fraud} \mid X, \text{alert})
$$

The modelling scope includes a Logistic Regression baseline and tree-based alternatives. The selected reviewer is a standard LightGBM binary classifier. Model and decision-threshold selection use the validation period.

Evaluation considers precision, recall, F1-score, PR-AUC, confusion matrices and asymmetric decision cost, with decision cost as the primary operational objective.

### 3. Human-AI Baselines

Implement and evaluate:

- AI Only;
- Random Deferral;
- Uncertainty Deferral.

These strategies provide reference points for measuring the value of human review before introducing analyst-specific routing.

### 4. Smart Analyst Routing

Learn analyst-specific decision-cost models using historical assignment and decision information. For each deferred alert, rank Team 1 analysts by predicted decision cost and select the preferred analyst in the unconstrained routing experiment.

### 5. Capacity-Aware Allocation

Enforce analyst-specific capacity constraints through a two-stage heuristic that first allocates preferred assignments and then processes overflow cases using alternative analysts with available capacity. Alerts that cannot receive human review retain the AI decision.

Evaluate the project-derived 100%, 75%, 50%, 25% and 10% reference-capacity scenarios. These are scarcity experiments based on the validation routing distribution, not the complete official FiFAR benchmark scenario suite.

### 6. Evaluation

Compare AI Only, Random Deferral, Uncertainty Deferral, Smart Analyst Routing and Capacity-Aware FraudOps on the final temporal evaluation period. Use decision cost, recall, false-positive rate and human-review utilisation to answer the three research questions.

### 7. FraudOps Dashboard

Present the frozen experimental results through an interactive dashboard covering:

- alerts processed, AI decisions and human reviews;
- frauds detected and missed, and false positives;
- analyst workloads, capacity utilisation and performance;
- decision cost and comparisons between strategies;
- the capacity versus performance trade-off.

The dashboard demonstrates the policies and their outcomes. It does not accept live bank applications, make new model predictions or operate a real analyst queue.

## Engineering Scope (v2.0)

The engineering extension turns the local dashboard into a separately packaged frontend and backend without changing the experimental evaluation.

| Area | Included scope |
| --- | --- |
| Application architecture | Streamlit frontend, FastAPI backend, shared dashboard calculations in the `fraudops` package |
| API contract | Versioned read-only endpoints, Pydantic response schemas and capacity validation |
| Data boundary | Backend access to the four frozen dashboard artifacts; frontend obtains metrics through HTTP |
| Local execution | Python 3.12 and uv, multi-stage Dockerfile, non-root containers, health checks and Docker Compose |
| Cloud deployment | Two Google Cloud Run services in `europe-west1`, with container images in Artifact Registry |
| Access control | Public frontend, IAM-protected backend, dedicated runtime service accounts and service-to-service ID tokens |
| CI | Ruff checks, automated tests and Docker integration checks on GitHub Actions |
| CD | Deployment from `main` or manual dispatch after quality checks, Linux AMD64 images, commit-based tags, Workload Identity Federation and cloud smoke tests |
| Operations | Cloud Logging and Monitoring, startup and liveness probes, scale-to-zero configuration, budget alerts and storage-retention configuration |
| Documentation | Architecture, API contract, deployment, security, methodology, limitations and release procedures |

The CI/CD workflow skips publication for pushes affecting only the README, documentation, cleanup policy or workflow configuration. A manual workflow dispatch can request a deployment when needed. This change does not constitute a full desired-state deployment mechanism.

The original cloud deployment stretch goal has been implemented using Google Cloud rather than Microsoft Azure. The deployment is a portfolio demonstration, not a production banking service. Cloud resources are configured operationally; the repository does not contain a complete infrastructure-as-code provisioning system.

## Out of Scope

The following exclusions remain intentional:

- reconstruction of the original FiFAR Alert Model;
- Anti-Money Laundering modelling and transaction-network analysis;
- Graph Neural Networks, unnecessary Deep Learning models and extensive explainability/XAI;
- reproduction of every Learning-to-Defer algorithm or state-of-the-art research benchmarking;
- distributed streaming infrastructure, Kubernetes and complex frontend development;
- live inference, model retraining services, live fraud ingestion, persistent analyst queues and operational case management;
- individual user authentication, application-level RBAC and production banking integration;
- production-grade availability, formal security or compliance certification, and comprehensive load testing;
- automated infrastructure provisioning and automatic rollback across both services.

## Remaining Stretch Goals

These are possible future extensions rather than requirements for either release scope.

### Multi-Team Evaluation

Evaluate additional FiFAR analyst teams, compare workload and routing behaviour across team compositions, and add team selection to the dashboard.

### Fairness Analysis

Investigate performance disparities between demographic groups, particularly the age-related bias represented in FiFAR, and assess how Human-AI routing affects those disparities.

### Advanced Learning to Defer

Implement and compare an additional Learning-to-Defer method from the literature.

## Definition of Done

### v1.0: Scientific and Demonstration Milestone

- [x] Reproducible FiFAR data preparation and focused exploratory data analysis.
- [x] AI fraud classification model and AI-only baseline.
- [x] Random and uncertainty-based deferral baselines.
- [x] Smart analyst routing and analyst capacity constraints.
- [x] Experimental comparison of Human-AI strategies and answers to RQ1–RQ3.
- [x] Functional dashboard, essential automated tests and original project documentation.

The engineering extension does not invalidate this completed milestone or require rerunning the experiments simply to publish the dashboard.

### v2.0: Engineering and Release Milestone

- [x] Separate frontend and backend with documented, versioned API contracts.
- [x] Reproducible local execution and healthy Docker Compose services.
- [x] Automated Python quality checks and container integration checks.
- [x] Cloud Run deployment with public frontend and authenticated backend invocation.
- [x] Keyless GitHub Actions deployment using Workload Identity Federation.
- [x] Successful cloud deployment smoke checks following the CI/CD setup.
- [x] Cloud logging, monitoring, health probes and budget alerts configured.
- [x] Artifact Registry retention policy configured in dry-run mode.
- [x] Validate the cleanup-policy simulation and enable automatic deletion after reviewing its results.
- [x] Complete and review the updated documentation and README.
- [x] Perform final release checks and publish the intended `v2.0.0` release.

The pending items reflect the operational and release state at the documentation stage. A zero-cost hosting outcome is a cost-control target, not a permanent guarantee or a scientific success criterion.

