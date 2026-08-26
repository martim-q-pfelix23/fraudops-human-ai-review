# FraudOps — Project Scope

## Project Overview

**FraudOps** is a capacity-aware Human-AI fraud alert review system built using the FiFAR dataset.

The project studies how machine learning models and human fraud analysts can collaborate when reviewing suspicious bank account applications under limited human review capacity.

The system must determine:

1. whether a fraud alert should be resolved automatically by an ML model or deferred to a human analyst;
2. which analyst should review the alert when human intervention is preferred;
3. how to allocate alerts while respecting analyst capacity constraints.

---

## Problem Statement

Given a set of bank account applications previously flagged as suspicious, develop a Human-AI decision system that determines whether each alert should be:

- resolved automatically by a machine learning model; or
- deferred to a specific fraud analyst.

The objective is to minimize the total cost of fraud decisions while respecting limited analyst capacity.

For an alert $x_i$, the decision policy selects:


$d(x_i) \in \{M, E_1, E_2, \dots, E_K\}$


where:

- $M$ represents the ML model;
- $E_j$ represents fraud analyst $j$.

Each analyst has limited capacity:


$\sum_i \mathbb{1}[d(x_i)=E_j] \leq C_j$


where $C_j$ is the capacity of analyst $j$.

---

## Project Objectives

The project will:

- understand and prepare the FiFAR fraud alert data;
- train an ML model capable of independently reviewing fraud alerts;
- establish Human-AI collaboration baselines;
- develop a strategy for selecting which alerts should be deferred;
- investigate whether selecting the appropriate analyst improves decisions;
- incorporate analyst capacity constraints into alert allocation;
- evaluate Human-AI strategies against an AI-only baseline;
- build an interactive dashboard demonstrating the final FraudOps system.

---

## Research Questions

### RQ1 — Does Human-AI collaboration improve fraud alert review?

Compare an AI-only system against systems that defer selected alerts to fraud analysts.

### RQ2 — Does analyst selection matter?

Determine whether intelligently assigning alerts to specific analysts performs better than assigning alerts without considering analyst expertise.

### RQ3 — How does limited analyst capacity affect performance?

Study the trade-off between available human review capacity and fraud decision quality.

---

## Core Scope

### 1. Data Understanding and Preparation

- Load and inspect the current FiFAR dataset.
- Understand alerts, labels, model scores, expert predictions and capacities.
- Perform focused exploratory data analysis.
- Investigate class imbalance and temporal structure.
- Prepare reproducible train, validation and test data pipelines.
- Prevent data leakage.

- Training: months 3–5
- Validation: month 6
- Final test: month 7

### 2. AI Fraud Model

Develop an ML model that estimates:


$P(Y=\text{fraud} \mid X, \text{alert})$


Required models:

- Logistic Regression baseline;
- one main tree-based model such as LightGBM or XGBoost.

Evaluation will consider metrics suitable for imbalanced classification, including:

- Precision;
- Recall;
- F1-score;
- PR-AUC;
- confusion matrix;
- decision cost.

Model selection and decision-threshold tuning will be performed using the validation period only. The final test period will be reserved for temporal out-of-sample evaluation.

### 3. Human-AI Baselines

Implement at least:

- AI Only;
- Random Deferral;
- Uncertainty-Based Deferral.

These strategies establish whether human review provides value before introducing more sophisticated routing.

### 4. Smart Analyst Routing

Develop a strategy that uses information about analyst behaviour to determine which analyst should review a deferred alert.

The exact methodology will be selected after exploring the FiFAR expert data.

### 5. Capacity-Aware Allocation

Enforce analyst capacity constraints during alert allocation.

Evaluate multiple human-capacity scenarios to study the relationship:

$
\text{Human Review Capacity}
\leftrightarrow
\text{Decision Quality / Cost}
$

### 6. Evaluation

Compare the main strategies:

- AI Only;
- Random Deferral;
- Uncertainty Deferral;
- Smart Analyst Routing;
- Capacity-Aware FraudOps.

The evaluation must answer the three project research questions rather than only report model metrics.

### 7. FraudOps Dashboard

Build a lightweight interactive dashboard presenting:

- number of alerts processed;
- AI vs human decisions;
- analyst workloads and capacity utilisation;
- fraud detection outcomes;
- false positives and false negatives;
- decision cost;
- comparison between Human-AI strategies.

The dashboard should demonstrate the project as a usable decision-support system rather than only a collection of notebooks.

---

## Out of Scope

FraudOps v1.0 will not include:

- reconstruction of the original FiFAR Alert Model;
- Anti-Money Laundering modelling;
- transaction-network analysis;
- Graph Neural Networks;
- extensive explainability/XAI;
- unnecessary Deep Learning models;
- reproduction of every Learning-to-Defer algorithm from the literature;
- distributed streaming infrastructure;
- Kubernetes;
- complex frontend development;
- state-of-the-art research benchmarking.

These exclusions are intentional to keep the project focused and achievable.

---

## Stretch Goals

Stretch goals will only be attempted after the core project is complete.

### Multi-Team Evaluation

Extend FraudOps beyond the current FiFAR Team 1 setting by evaluating additional analyst teams, comparing workload/routing behaviour across team compositions, and adding team selection to the dashboard.

### Fairness Analysis

Investigate whether Human-AI routing affects performance disparities between demographic groups, particularly the age-related bias represented in FiFAR.

### Advanced Learning to Defer

Implement and compare a more advanced Learning-to-Defer method from the literature.

### Cloud Deployment

Containerize the FraudOps dashboard using Docker and deploy the application to Microsoft Azure.

Cloud deployment is intended as a practical introduction to containerised cloud applications and is not required for the core ML system.

---

## Definition of Done

FraudOps v1.0 is considered complete when the project contains:

- [x] reproducible FiFAR data pipeline;
- [x] focused exploratory data analysis;
- [x] AI fraud classification model;
- [x] AI-only baseline;
- [x] Random Deferral baseline;
- [x] Uncertainty Deferral baseline;
- [x] smart analyst routing;
- [x] analyst capacity constraints;
- [x] experimental comparison of Human-AI strategies;
- [x] answers to RQ1, RQ2 and RQ3;
- [x] functional FraudOps dashboard;
- [x] essential automated tests;
- [x] professional project documentation and README.

Stretch goals are not required for FraudOps v1.0 to be considered complete.