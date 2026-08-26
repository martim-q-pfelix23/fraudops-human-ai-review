# FraudOps Methodology

## 1. Problem Definition

FraudOps treats fraud alert review as a joint **decision and resource-allocation** problem. For every alert, the system must decide whether to retain the AI decision or route the alert to a human analyst. When human review is selected, the system must also determine which analyst should receive the case under analyst-specific capacity constraints.

The operational loss is the asymmetric FiFAR decision cost:

\[
C = 0.057\,FP + 1.0\,FN
\]

where false negatives are substantially more expensive than false positives.

## 2. Dataset and Experimental Unit

The project uses the 2025 Financial Fraud Alert Review Dataset (FiFAR). FiFAR contains 30,622 bank-account-opening applications that were already flagged by an upstream alert model, together with fraud labels, the upstream model score, predictions from 50 synthetic fraud analysts, and training/testbed capacity configurations.

FraudOps v1.0 focuses on **FiFAR Team 1**, a 10-analyst operational team.

## 3. Temporal Split

To avoid using contemporaneous validation data for model fitting, the alert population is split chronologically:

- months 3–5: training — 20,765 alerts;
- month 6: validation — 5,400 alerts;
- month 7: final evaluation — 4,457 alerts.

Model selection, threshold selection, deferral design, analyst-routing development, and the reference capacity distribution are based on training/validation data. Human-AI test outcomes are evaluated on month 7.

## 4. Leakage Policy

The project uses a strict distinction between information available at routing time and oracle information available only for simulation.

### Available to FraudOps

- alert features;
- upstream `model_score`;
- historical analyst assignments;
- historical analyst decisions;
- declared analyst capacities.

### Oracle / post-decision information

- future expert predictions;
- future analyst error probabilities;
- synthetic expert generation parameters.

Full future expert predictions are never used to select an analyst. They are queried only **after the assignment decision** in order to simulate the selected analyst's realised decision and calculate experimental outcomes.

Post-hoc oracle analyses are explicitly labelled as diagnostics and are not used as deployable routing policies.

## 5. AI Fraud Reviewer

The final AI reviewer is a standard LightGBM binary classifier trained on months 3–5.

### Features

Thirty predictive variables are used. `fraud_bool`, `month`, and the constant `device_fraud_count` are excluded. The upstream `model_score` is retained because it is available when the alert reaches the FraudOps review layer.

### Frozen configuration

- `n_estimators = 141`
- `learning_rate = 0.03`
- `num_leaves = 31`
- `min_child_samples = 50`
- `colsample_bytree = 0.8`
- `reg_lambda = 1.0`
- `random_state = 42`

The decision threshold is selected on month 6 by minimising asymmetric decision cost. The frozen threshold is approximately **0.060516**.

A cost-weighted LightGBM alternative was tested but did not improve validation decision cost, so the standard LightGBM model was retained.

## 6. Human-AI Baselines

### AI Only

Every alert is resolved using the frozen AI model.

### Random Deferral

A fixed human-review budget is selected uniformly at random and each deferred alert is assigned to a random Team 1 analyst. Results are averaged over 100 random seeds.

### Uncertainty Deferral

The review budget is fixed at `10 / 11` of alerts, consistent with the project reference setting. Alerts with the smallest absolute distance from the frozen AI threshold are prioritised for human review:

\[
u_i = |\hat p_i - t_{AI}|
\]

Analyst selection remains random, isolating the value of choosing which alerts to review.

## 7. Smart Analyst Routing

For each analyst, FraudOps trains a separate LightGBM regressor to predict the **realised decision cost** of that analyst on an alert.

The training target is:

- 0 for a correct decision;
- 0.057 for a false positive;
- 1 for a false negative.

Each analyst model is trained only on historical alerts actually assigned to that analyst during months 3–5. No unobserved counterfactual expert decisions are used for router training.

For a deferred alert, the router predicts the expected decision cost for every Team 1 analyst and selects:

\[
E^*(x) = \arg\min_j \widehat{C}(x,E_j)
\]

This strategy is evaluated against random analyst assignment while holding the deferred alert set fixed.

## 8. Capacity-Aware Allocation

The unconstrained validation Smart Router assignment distribution defines the **reference capacity mix** for the project scarcity experiments. The reference mix is then scaled to 100%, 75%, 50%, 25%, and 10% total human capacity.

This is a project-designed scarcity experiment, not the complete set of official FiFAR benchmark capacity scenarios.

Allocation occurs in two stages:

1. alerts selected for human review are ordered by AI uncertainty;
2. preferred analyst assignments are reserved first;
3. genuine overflow cases are assigned to the next-lowest predicted-cost analyst with remaining capacity;
4. alerts outside the available human-review budget retain the AI decision.

The two-stage reservation is important: it prevents early fallback assignments from consuming slots required by later cases whose preferred analyst has not yet been processed.

The 100% validation scenario is required to reproduce the unconstrained Smart Router exactly as an allocation invariant.

## 9. Final Evaluation

The final month-7 comparison includes:

- AI Only;
- Random Deferral;
- Uncertainty Deferral;
- Smart Analyst Routing;
- Capacity-Aware FraudOps.

Randomised baselines report means across 100 runs. Smart routing and capacity-aware allocation are deterministic given the frozen models and policies.

The primary comparison metric is average asymmetric decision cost. Recall and false-positive rate are retained to explain how policies alter the error trade-off.

## 10. Final Test Results

| Strategy | Recall | FPR | Average cost |
| --- | ---: | ---: | ---: |
| AI Only | 0.9015 | 0.7197 | 0.05018 |
| Random Deferral | 0.8915 | 0.4536 | 0.03905 |
| Uncertainty Deferral | 0.8946 | 0.4394 | 0.03786 |
| Smart Analyst Routing | 0.8762 | 0.2656 | **0.03247** |
| Capacity-Aware FraudOps (100%) | 0.8748 | 0.2872 | 0.03373 |

The unconstrained Smart Router produces the lowest final test cost. The small gap between unconstrained routing and 100% capacity-aware routing is caused by a change in analyst demand between validation and test, demonstrating that **capacity mix matters, not just total staffing**.
