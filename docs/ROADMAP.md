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
- [x] Create initial Git repository commit.
- [x] Create remote GitHub repository.

### Exit Criteria

The repository is reproducible, documented and ready for data exploration.

---

# Phase 1 — FiFAR Data Understanding

## Goal

Understand the actual structure of the FiFAR dataset before making modelling decisions.

### Tasks

- [x] Download the current FiFAR dataset.
- [x] Document all relevant files and their relationships.
- [x] Inspect alert features and target.
- [x] Inspect `model_score`.
- [x] Inspect synthetic expert predictions.
- [x] Inspect capacity/testbed configuration.
- [x] Verify class distribution within the alert population.
- [x] Understand temporal structure and provided splits.
- [x] Identify missing values and categorical variables.
- [x] Check for potential leakage.
- [x] Produce a focused EDA notebook/report.

### Questions to Answer

- What exactly constitutes an alert in the available files?
An alert is a bank account application that was flagged as sufficiently suspicious by the upstream FiFAR Alert Model and therefore selected for fraud review.

- How many alerts are available?
The FiFAR alert population contains 30,622 alerts.

- What proportion of alerts are truly fraudulent?
12.13% of the alerts are fraudulent: 3,714 fraudulent cases out of 30,622 alerts.

- Which information is available to the ML model?
The model can use the alert features and the upstream model_score, since both are available when the alert reaches the FraudOps review stage. Information generated after analyst assignment must not be used as predictive input.

- Which information is available about each analyst?
Historical analyst assignments and decisions can be used to learn analyst behaviour. Analyst capacity is also available as an operational constraint. Synthetic generation parameters and future expert predictions are considered oracle information and must not be exposed to the routing policy.

- How are analyst predictions represented?
expert_predictions.parquet contains one row per alert and one column per synthetic analyst. Each value represents the decision that a specific analyst would make for that alert.

- How are analyst capacities represented?
Analyst capacities are provided in capacity.csv. For each batch, the file specifies the maximum number of alerts that each analyst is allowed to review.

- How should train, validation and test data be separated?
Training uses months 3–5, validation uses month 6 and the final test set uses month 7, preserving the temporal ordering of the FiFAR benchmark.

### Exit Criteria

We can describe the complete FiFAR data flow and create model-ready datasets without leakage.

---

# Phase 2 — AI Fraud Model

## Goal

Build a reliable AI-only fraud alert reviewer that serves as the main baseline.

### Tasks

- [x] Define preprocessing pipeline.
- [x] Train Logistic Regression baseline.
- [x] Train one main tree-based model.
- [x] Handle class imbalance appropriately.
- [x] Select evaluation metrics.
- [x] Evaluate Precision, Recall, F1 and PR-AUC.
- [x] Compute confusion matrix.
- [x] Implement decision-cost evaluation.
- [x] Select the final AI baseline.

### Exit Criteria

A reproducible model can independently review fraud alerts and produce fraud probabilities.

### Phase 2 Outcome

The final AI decision maker is a standard LightGBM classifier selected exclusively using the validation period.

Final configuration:

- Training period: months 3–5
- Validation period: month 6
- Final test period: month 7
- `num_leaves = 31`
- `min_child_samples = 50`
- `learning_rate = 0.03`
- Best boosting iteration: 141
- Validation-selected decision threshold: approximately 0.0605

The model achieved the lowest validation decision cost among the evaluated AI baselines.

On the future test period, LightGBM achieved:

- PR-AUC: 0.3336
- ROC-AUC: 0.6979
- Recall: 0.9015
- False Positive Rate: 0.7197
- Average decision cost: 0.05018

Full Rejection achieved a lower test decision cost of 0.04791. This result is retained rather than optimised away and provides a challenging baseline for the subsequent Human-AI collaboration experiments.

---

# Phase 3 — Human-AI Baselines

## Goal

Measure whether simple human deferral improves over AI-only decisions.

### Tasks

- [x] Implement AI Only policy.
- [x] Implement Random Deferral.
- [x] Implement Uncertainty-Based Deferral.
- [x] Define a common evaluation interface for decision policies.
- [x] Compare Human-AI baselines against AI Only.
- [x] Analyse when human review helps and when it hurts.

### Exit Criteria

We know whether simple deferral provides measurable value.
Simple Human-AI deferral policies are reproducibly evaluated under a common interface, and the conditions under which human review improves or worsens AI decisions are understood.

---

# Phase 4 — Smart Analyst Routing

## Goal

Use differences between analysts to intelligently assign deferred alerts.

### Tasks

- [x] Analyse individual analyst performance.
- [x] Identify differences in analyst behaviour.
- [x] Define a simple analyst-selection baseline.
- [x] Develop a smarter analyst-routing strategy.
- [x] Compare smart routing against random analyst assignment.
- [x] Evaluate analyst specialisation/complementarity.

### Exit Criteria

Deferred alerts can be assigned to analysts using a strategy that outperforms uninformed analyst selection.

---

# Phase 5 — Capacity-Aware FraudOps

## Goal

Introduce realistic human review constraints.

### Tasks

- [x] Represent analyst capacities in the allocation system.
- [x] Prevent assignments beyond analyst capacity.
- [x] Define fallback behaviour when the preferred analyst is unavailable.
- [x] Evaluate multiple capacity scenarios.
- [x] Measure analyst utilisation.
- [x] Measure decision performance and cost under each scenario.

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

**Yes.**

AI Only achieved an average test decision cost of **0.05018**.

Random Deferral reduced the average cost to approximately **0.03905**, representing a reduction of approximately **22.2%** relative to AI Only.

Uncertainty Deferral further reduced cost to approximately **0.03786**, corresponding to a reduction of approximately **24.6%** relative to AI Only.

These results show that human participation provides substantial operational value under the FiFAR asymmetric decision-cost function. Uncertainty-based case selection provides an additional but smaller benefit beyond random human deferral.

---

#### RQ2

Does selecting the appropriate fraud analyst improve performance?

**Yes.**

With the human-review set held fixed, Uncertainty Deferral with random analyst assignment achieved an average decision cost of approximately **0.03786**.

The Smart Analyst Router reduced this to **0.03247**, an improvement of approximately **14.2%** relative to random analyst assignment under the same deferral policy.

The result demonstrates that analyst identity matters and that case-specific analyst routing provides additional value beyond simply introducing human review.

---

#### RQ3

How does limited analyst capacity affect decision quality and cost?

Human capacity has a clear impact on the operational performance of FraudOps.

Average decision cost decreased monotonically as human-review capacity increased:

- AI Only: **0.05018**
- 10% capacity: **0.04791**
- 25% capacity: **0.04386**
- 50% capacity: **0.03861**
- 75% capacity: **0.03538**
- 100% capacity: **0.03373**

The full reference-capacity scenario therefore reduced decision cost by approximately **32.8%** relative to AI Only.

However, additional human capacity does not improve all classification metrics monotonically. Higher levels of human review substantially reduce false positive rates but can also reduce fraud recall because analysts introduce their own false-negative errors.

The unconstrained Smart Analyst Router achieved a lower cost (**0.03247**) than Capacity-Aware FraudOps at 100% reference capacity (**0.03373**), despite both reviewing approximately the same number of alerts.

This difference reflects analyst-specific capacity constraints. The distribution of analyst demand changed between validation and test, meaning that total human capacity alone is insufficient: performance also depends on whether capacity is available among the analysts preferred for the current alert population.

Overall, limited capacity creates two operational costs:

1. fewer alerts can receive human review;
2. capacity distribution may prevent alerts from reaching their preferred analyst.

### Outputs

- [x] Final results table.
- [x] Capacity-performance analysis.
- [x] Decision-cost analysis.
- [x] Analyst workload analysis.
- [x] Clear answers to RQ1, RQ2 and RQ3.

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

- [x] Build dashboard.
- [x] Connect dashboard to final experiment outputs.
- [x] Add clear plots and KPI summaries.
- [x] Ensure the application runs locally from a clean environment.

### Exit Criteria

A user can run the application and understand the FraudOps system without inspecting the implementation notebooks.

---

# Phase 8 — Project Finalisation

## Goal

Prepare FraudOps for GitHub, CV and technical interviews.

### Tasks

- [x] Add essential automated tests.
- [x] Run code quality checks.
- [x] Remove unnecessary experimental files.
- [x] Finalise project structure.
- [x] Write professional README.
- [x] Document methodology and architecture.
- [x] Document limitations.
- [x] Add final results.
- [x] Add screenshots of the dashboard.
- [x] Verify clean installation from repository.
- [ ] Tag `v1.0.0`.

### Exit Criteria

FraudOps is complete, reproducible and portfolio-ready.

---

# Stretch Goals

Only attempt these after the v1.0 core is complete.

## Multi-Team Evaluation

Extend FraudOps beyond the current FiFAR Team 1 experimental setting.

- evaluate the routing framework across additional FiFAR analyst teams;
- compare analyst specialisation and capacity effects across teams;
- study whether the conclusions generalise across different team compositions;
- add team selection to the FraudOps dashboard.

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