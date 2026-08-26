# FraudOps Architecture

## Overview

FraudOps v1.0 separates **experimental computation**, **reusable decision logic**, and **product presentation**.

```text
notebooks/                      Experimental development and final evaluation
        │
        ├── uses ───────────────► src/fraudops/
        │                         ├── evaluation.py
        │                         ├── routing.py
        │                         └── capacity.py
        │
        └── exports ────────────► data/processed/dashboard/
                                      │
                                      ▼
                                   app.py
                               Streamlit dashboard
```

The dashboard never retrains models or executes notebooks. It consumes frozen final-test artifacts exported by the final evaluation notebook.

## Components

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

The module is deliberately agnostic to train/validation/test months and to a particular FiFAR team.

### `src/fraudops/capacity.py`

Contains reusable resource-allocation logic:

- convert analyst capacity shares into integer slot counts;
- enforce analyst-specific capacities;
- reserve preferred assignments before fallback routing;
- select next-best analysts when preferred capacity is unavailable;
- retain the AI decision when the human budget is exhausted.

### `notebooks/`

The notebooks remain the experimental record rather than becoming thin wrappers around a hidden pipeline.

They contain:

- data loading and temporal splits;
- feature preparation;
- model configuration and validation;
- baseline construction;
- experimental scenarios;
- result tables and visualisations;
- interpretation and research-question answers.

Reusable mechanics are imported from `src/fraudops` to avoid copy-paste duplication.

### `data/processed/dashboard/`

Contains only small, frozen derived artifacts needed to demonstrate the final system:

- `final_strategy_results.csv`;
- `capacity_results.csv`;
- `analyst_capacities.csv`;
- `test_decisions.parquet`.

Raw FiFAR data is intentionally excluded from Git.

### `app.py`

The Streamlit application is a read-only demonstration layer over the frozen experiment outputs. It provides:

- capacity-scenario selection;
- operations KPIs;
- analyst workload and performance;
- strategy comparison;
- capacity-performance visualisation.

## Decision Flow

```mermaid
flowchart TD
    A[Alert reaches FraudOps] --> B[AI fraud probability]
    B --> C[Distance to frozen AI threshold]
    C --> D{Human-review budget?}
    D -- No --> E[AI decision]
    D -- Yes --> F[Predict cost for each analyst]
    F --> G[Rank analysts]
    G --> H{Preferred analyst capacity available?}
    H -- Yes --> I[Assign preferred analyst]
    H -- No --> J[Try next-best analyst]
    J --> K{Any capacity available?}
    K -- Yes --> I
    K -- No --> E
    E --> L[Final system decision]
    I --> L
```

## Reproducibility Boundary

There are two intended usage modes.

### Dashboard demonstration

No raw dataset is required. The versioned derived artifacts are sufficient.

### Full experiment reproduction

The user must separately download FiFAR and place it under `data/raw/FiFAR/`. The notebooks can then be executed in numerical order.

This separation keeps the Git repository small while making the visible product immediately runnable.
