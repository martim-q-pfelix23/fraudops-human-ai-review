# FraudOps — Roadmap

## Timeline

**Project window:** 17 August 2026 → 14 September 2026

Expected working rhythm:

- approximately 2 hours per project session;
- consistent progress over intensive long sessions;
- stop at natural milestones to avoid unnecessary fatigue.

---

# Phase 0 — Project Foundation

## Goal

Create a clean, reproducible project foundation before working with the FiFAR data.

### Tasks

- [x] Define the project problem.
- [x] Define FraudOps v1.0 scope.
- [x] Create Python project.
- [x] Configure Python 3.12 environment.
- [x] Configure `src/` package layout.
- [x] Create `.gitignore`.
- [x] Create `PROJECT_SCOPE.md`.
- [x] Create `ROADMAP.md`.
- [ ] Create initial Git repository commit.
- [ ] Create remote GitHub repository.

### Exit Criteria

The repository is reproducible, documented and ready for data exploration.

---

# Phase 1 — FiFAR Data Understanding

## Goal

Understand the actual structure of the FiFAR dataset before making modelling decisions.

### Tasks

- [ ] Download the current FiFAR dataset.
- [ ] Document all relevant files and their relationships.
- [ ] Inspect alert features and target.
- [ ] Inspect `model_score`.
- [ ] Inspect synthetic expert predictions.
- [ ] Inspect capacity/testbed configuration.
- [ ] Verify class distribution within the alert population.
- [ ] Understand temporal structure and provided splits.
- [ ] Identify missing values and categorical variables.
- [ ] Check for potential leakage.
- [ ] Produce a focused EDA notebook/report.

### Questions to Answer

- What exactly constitutes an alert in the available files?
- How many alerts are available?
- What proportion of alerts are truly fraudulent?
- Which information is available to the ML model?
- Which information is available about each analyst?
- How are analyst predictions represented?
- How are analyst capacities represented?
- How should train, validation and test data be separated?

### Exit Criteria

We can describe the complete FiFAR data flow and create model-ready datasets without leakage.

---

# Phase 2 — AI Fraud Model

## Goal

Build a reliable AI-only fraud alert reviewer that serves as the main baseline.

### Tasks

- [ ] Define preprocessing pipeline.
- [ ] Train Logistic Regression baseline.
- [ ] Train one main tree-based model.
- [ ] Handle class imbalance appropriately.
- [ ] Select evaluation metrics.
- [ ] Evaluate Precision, Recall, F1 and PR-AUC.
- [ ] Compute confusion matrix.
- [ ] Implement decision-cost evaluation.
- [ ] Select the final AI baseline.

### Exit Criteria

A reproducible model can independently review fraud alerts and produce fraud probabilities.

---

# Phase 3 — Human-AI Baselines

## Goal

Measure whether simple human deferral improves over AI-only decisions.

### Tasks

- [ ] Implement AI Only policy.
- [ ] Implement Random Deferral.
- [ ] Implement Uncertainty-Based Deferral.
- [ ] Define a common evaluation interface for decision policies.
- [ ] Compare Human-AI baselines against AI Only.
- [ ] Analyse when human review helps and when it hurts.

### Exit Criteria

We know whether simple deferral provides measurable value.

---

# Phase 4 — Smart Analyst Routing

## Goal

Use differences between analysts to intelligently assign deferred alerts.

### Tasks

- [ ] Analyse individual analyst performance.
- [ ] Identify differences in analyst behaviour.
- [ ] Define a simple analyst-selection baseline.
- [ ] Develop a smarter analyst-routing strategy.
- [ ] Compare smart routing against random analyst assignment.
- [ ] Evaluate analyst specialisation/complementarity.

### Exit Criteria

Deferred alerts can be assigned to analysts using a strategy that outperforms uninformed analyst selection.

---

# Phase 5 — Capacity-Aware FraudOps

## Goal

Introduce realistic human review constraints.

### Tasks

- [ ] Represent analyst capacities in the allocation system.
- [ ] Prevent assignments beyond analyst capacity.
- [ ] Define fallback behaviour when the preferred analyst is unavailable.
- [ ] Evaluate multiple capacity scenarios.
- [ ] Measure analyst utilisation.
- [ ] Measure decision performance and cost under each scenario.

Possible capacity scenarios:

- 100%
- 75%
- 50%
- 25%
- 10%
- AI Only

### Exit Criteria

FraudOps can allocate alerts under limited human capacity and quantify the trade-off between human resources and decision quality.

---

# Phase 6 — Final Experimental Evaluation

## Goal

Answer the project research questions with controlled experiments.

### Strategies to Compare

- AI Only
- Random Deferral
- Uncertainty Deferral
- Smart Analyst Routing
- Capacity-Aware FraudOps

### Research Questions

#### RQ1

Does Human-AI collaboration improve fraud alert review compared with AI alone?

#### RQ2

Does selecting the appropriate fraud analyst improve performance?

#### RQ3

How does limited analyst capacity affect decision quality and cost?

### Outputs

- [ ] Final results table.
- [ ] Capacity-performance analysis.
- [ ] Decision-cost analysis.
- [ ] Analyst workload analysis.
- [ ] Clear answers to RQ1, RQ2 and RQ3.

### Exit Criteria

The experimental results support clear and defensible conclusions.

---

# Phase 7 — FraudOps Dashboard

## Goal

Turn the experimental system into a demonstrable fraud operations product.

### Dashboard Components

#### Operations Overview

- alerts processed;
- AI decisions;
- human reviews;
- frauds detected;
- frauds missed;
- false positives;
- decision cost.

#### Analyst Workload

- assigned alerts;
- capacity;
- utilisation;
- analyst performance.

#### Strategy Comparison

Compare:

- AI Only;
- Human-AI baselines;
- final FraudOps strategy.

### Tasks

- [ ] Build dashboard.
- [ ] Connect dashboard to final experiment outputs.
- [ ] Add clear plots and KPI summaries.
- [ ] Ensure the application runs locally from a clean environment.

### Exit Criteria

A user can run the application and understand the FraudOps system without inspecting the implementation notebooks.

---

# Phase 8 — Project Finalisation

## Goal

Prepare FraudOps for GitHub, CV and technical interviews.

### Tasks

- [ ] Add essential automated tests.
- [ ] Run code quality checks.
- [ ] Remove unnecessary experimental files.
- [ ] Finalise project structure.
- [ ] Write professional README.
- [ ] Document methodology and architecture.
- [ ] Document limitations.
- [ ] Add final results.
- [ ] Add screenshots of the dashboard.
- [ ] Verify clean installation from repository.
- [ ] Tag `v1.0.0`.

### Exit Criteria

FraudOps is complete, reproducible and portfolio-ready.

---

# Stretch Goals

Only attempt these after the v1.0 core is complete.

## Fairness Analysis

Study whether Human-AI routing affects disparities between demographic groups.

## Advanced Learning to Defer

Implement a more advanced Learning-to-Defer method and compare it with the project strategy.

## Cloud Deployment

- containerise FraudOps with Docker;
- deploy the dashboard to Microsoft Azure;
- document the deployment process.

---

# Definition of Success

The project is successful if it produces a defensible answer to:

> How should a fraud-review system allocate suspicious cases between an ML model and limited human analysts?

The objective is not to implement every possible Learning-to-Defer method.

The objective is to build, evaluate and demonstrate a coherent Human-AI fraud decision system.