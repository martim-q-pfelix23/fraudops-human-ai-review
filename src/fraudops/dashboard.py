from pathlib import Path

import pandas as pd


def calculate_overview(
    data_dir: Path,
    scenario: str,
) -> dict[str, str | int | float]:
    """Calculate operational KPIs for a capacity scenario."""

    decisions = pd.read_parquet(data_dir / "test_decisions.parquet")

    capacity_results = pd.read_csv(data_dir / "capacity_results.csv")

    scenario_data = decisions.loc[decisions["scenario"] == scenario]

    alerts_processed = len(scenario_data)

    if alerts_processed == 0:
        raise ValueError(f"No data found for scenario: {scenario}")

    human_reviews = int(scenario_data["human_reviewed"].sum())

    ai_decisions = alerts_processed - human_reviews

    actual = scenario_data["fraud_bool"]
    predicted = scenario_data["final_prediction"]

    frauds_detected = int(((actual == 1) & (predicted == 1)).sum())

    frauds_missed = int(((actual == 1) & (predicted == 0)).sum())

    false_positives = int(((actual == 0) & (predicted == 1)).sum())

    decision_cost = float(scenario_data["decision_cost"].sum())

    ai_total_cost = float(
        capacity_results.loc[
            capacity_results["scenario"] == "AI Only",
            "total_cost",
        ].iloc[0]
    )

    cost_change_vs_ai = (decision_cost - ai_total_cost) / ai_total_cost

    return {
        "scenario": scenario,
        "alerts_processed": alerts_processed,
        "human_reviews": human_reviews,
        "ai_decisions": ai_decisions,
        "human_review_rate": human_reviews / alerts_processed,
        "frauds_detected": frauds_detected,
        "frauds_missed": frauds_missed,
        "false_positives": false_positives,
        "decision_cost": decision_cost,
        "cost_change_vs_ai": cost_change_vs_ai,
    }


def calculate_analyst_workload(
    data_dir: Path,
    scenario: str,
) -> list[dict]:
    decisions = pd.read_parquet(data_dir / "test_decisions.parquet")

    capacities = pd.read_csv(data_dir / "analyst_capacities.csv")

    scenario_capacities = capacities.loc[capacities["scenario"] == scenario].copy()

    human_data = decisions.loc[
        (decisions["scenario"] == scenario) & decisions["human_reviewed"]
    ].copy()

    human_data["is_fraud"] = (human_data["fraud_bool"] == 1).astype(int)

    human_data["fraud_detected"] = (
        (human_data["fraud_bool"] == 1) & (human_data["final_prediction"] == 1)
    ).astype(int)

    workload = (
        human_data.groupby("assignment")
        .agg(
            assigned_alerts=("case_id", "count"),
            average_cost=("decision_cost", "mean"),
            accuracy=("correct", "mean"),
            fraud_cases=("is_fraud", "sum"),
            frauds_detected=("fraud_detected", "sum"),
        )
        .reset_index()
        .rename(columns={"assignment": "analyst"})
    )

    workload = workload.merge(
        scenario_capacities[["analyst", "capacity"]],
        on="analyst",
        how="left",
    )

    workload["utilisation"] = workload["assigned_alerts"] / workload["capacity"]

    workload["fraud_recall"] = workload["frauds_detected"] / workload[
        "fraud_cases"
    ].replace(0, float("nan"))

    workload = workload.sort_values(
        "assigned_alerts",
        ascending=False,
    )

    return (
        workload.astype(object)
        .where(pd.notna(workload), None)
        .to_dict(orient="records")
    )


def calculate_strategy_comparison(
    data_dir: Path,
) -> dict:
    results = pd.read_csv(data_dir / "final_strategy_results.csv")

    strategy_order = [
        "AI Only",
        "Random Deferral",
        "Uncertainty Deferral",
        "Smart Analyst Routing",
        "Capacity-Aware FraudOps (100%)",
    ]

    comparison = results.set_index("strategy").reindex(strategy_order).reset_index()

    best_strategy = comparison.sort_values("average_cost").iloc[0]

    ai_average_cost = float(
        comparison.loc[
            comparison["strategy"] == "AI Only",
            "average_cost",
        ].iloc[0]
    )

    best_average_cost = float(best_strategy["average_cost"])

    relative_improvement = (ai_average_cost - best_average_cost) / ai_average_cost

    return {
        "best_strategy": best_strategy["strategy"],
        "best_average_cost": best_average_cost,
        "relative_improvement": relative_improvement,
        "strategies": comparison.to_dict(orient="records"),
    }


def calculate_capacity_comparison(
    data_dir: Path,
) -> list[dict]:
    results = pd.read_csv(data_dir / "capacity_results.csv")

    capacity_order = [
        "AI Only",
        "10%",
        "25%",
        "50%",
        "75%",
        "100%",
    ]

    comparison = results.set_index("scenario").reindex(capacity_order).reset_index()

    return comparison.to_dict(orient="records")
