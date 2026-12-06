from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from fraudops.dashboard import (
    calculate_analyst_workload,
    calculate_capacity_comparison,
    calculate_overview,
    calculate_strategy_comparison,
)

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data" / "processed" / "dashboard"

Capacity = Literal["10", "25", "50", "75", "100"]

app = FastAPI(
    title="FraudOps API",
    description="Capacity-aware Human-AI fraud review analytics.",
    version="1.0.0",
)


class OperationsOverview(BaseModel):
    scenario: str
    alerts_processed: int
    human_reviews: int
    ai_decisions: int
    human_review_rate: float
    frauds_detected: int
    frauds_missed: int
    false_positives: int
    decision_cost: float
    cost_change_vs_ai: float


class AnalystWorkload(BaseModel):
    analyst: str
    assigned_alerts: int
    average_cost: float
    accuracy: float
    fraud_cases: int
    frauds_detected: int
    capacity: int
    utilisation: float
    fraud_recall: float | None


class StrategyResult(BaseModel):
    strategy: str
    human_review_rate: float
    recall: float
    fpr: float
    average_cost: float
    cost_std: float
    cost_reduction_vs_ai: float
    relative_cost_reduction_vs_ai: float


class StrategyComparison(BaseModel):
    best_strategy: str
    best_average_cost: float
    relative_improvement: float
    strategies: list[StrategyResult]


class CapacityResult(BaseModel):
    scenario: str
    total_capacity: int
    human_reviews: int
    human_review_rate: float
    recall: float
    fpr: float
    total_cost: float
    average_cost: float
    cost_reduction_vs_ai: float
    relative_cost_reduction_vs_ai: float


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/scenarios")
def get_scenarios():
    return {
        "scenarios": [100, 75, 50, 25, 10],
    }


@app.get(
    "/api/v1/scenarios/{capacity}/overview",
    response_model=OperationsOverview,
)
def get_overview(capacity: Capacity):
    return calculate_overview(
        data_dir=DATA_DIR,
        scenario=f"{capacity}%",
    )


@app.get(
    "/api/v1/scenarios/{capacity}/analysts",
    response_model=list[AnalystWorkload],
)
def get_analysts(capacity: Capacity):
    return calculate_analyst_workload(
        data_dir=DATA_DIR,
        scenario=f"{capacity}%",
    )


@app.get(
    "/api/v1/strategies",
    response_model=StrategyComparison,
)
def get_strategies():
    return calculate_strategy_comparison(DATA_DIR)


@app.get(
    "/api/v1/capacity",
    response_model=list[CapacityResult],
)
def get_capacity():
    return calculate_capacity_comparison(DATA_DIR)
