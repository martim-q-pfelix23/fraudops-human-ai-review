import os

import httpx2
import pandas as pd
import streamlit as st
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.id_token import fetch_id_token

# --------------------------------------------------
# Configuration
# --------------------------------------------------

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

API_AUTH_MODE = os.getenv("API_AUTH_MODE", "none")

st.set_page_config(
    page_title="FraudOps",
    page_icon="🔎",
    layout="wide",
)


# --------------------------------------------------
# Data
# --------------------------------------------------


def get_api_headers() -> dict[str, str]:
    if API_AUTH_MODE == "none":
        return {}

    if API_AUTH_MODE != "google":
        raise ValueError("Unsupported API authentication mode.")

    token = fetch_id_token(
        Request(),
        API_BASE_URL,
    )

    return {"Authorization": f"Bearer {token}"}


try:
    api_headers = get_api_headers()

except (GoogleAuthError, ValueError):
    st.error("Unable to authenticate with the FraudOps API.")
    st.stop()


def api_get(path: str):
    try:
        response = httpx2.get(
            f"{API_BASE_URL}{path}",
            headers=api_headers,
            timeout=30.0,
        )

        response.raise_for_status()

        return response.json()

    except (httpx2.HTTPError, ValueError):
        st.error(
            "Unable to retrieve data from the FraudOps API. "
            "Please check that the backend is running."
        )

        st.stop()


# --------------------------------------------------
# Header
# --------------------------------------------------

st.title("FraudOps")

st.caption("Capacity-aware Human-AI fraud alert review")


# --------------------------------------------------
# Scenario Selection
# --------------------------------------------------

scenarios = api_get("/api/v1/scenarios")

scenario_order = [f"{capacity}%" for capacity in scenarios["scenarios"]]

selected_scenario = st.sidebar.selectbox(
    "Human review capacity",
    options=scenario_order,
    index=0,
)

st.sidebar.caption("Evaluation team: FiFAR Team 1 · 10 analysts")

capacity = selected_scenario.removesuffix("%")

# --------------------------------------------------
# Operations KPIs
# --------------------------------------------------

overview = api_get(f"/api/v1/scenarios/{capacity}/overview")

alerts_processed = overview["alerts_processed"]
human_reviews = overview["human_reviews"]
ai_decisions = overview["ai_decisions"]
human_review_rate = overview["human_review_rate"]

frauds_detected = overview["frauds_detected"]
frauds_missed = overview["frauds_missed"]
false_positives = overview["false_positives"]

decision_cost = overview["decision_cost"]
cost_change_vs_ai = overview["cost_change_vs_ai"]


# --------------------------------------------------
# Operations Overview
# --------------------------------------------------

st.header("Operations Overview")

row_1 = st.columns(4)

row_1[0].metric(
    "Alerts Processed",
    f"{alerts_processed:,}",
)

row_1[1].metric(
    "AI Decisions",
    f"{ai_decisions:,}",
)

row_1[2].metric(
    "Human Reviews",
    f"{human_reviews:,}",
)

row_1[3].metric(
    "Human Review Rate",
    f"{human_review_rate:.1%}",
)

row_2 = st.columns(4)

row_2[0].metric(
    "Frauds Detected",
    f"{frauds_detected:,}",
)

row_2[1].metric(
    "Frauds Missed",
    f"{frauds_missed:,}",
)

row_2[2].metric(
    "False Positives",
    f"{false_positives:,}",
)

row_2[3].metric(
    "Decision Cost",
    f"{decision_cost:.3f}",
    delta=(f"{cost_change_vs_ai:+.1%} vs AI"),
    delta_color="inverse",
)


# --------------------------------------------------
# Analyst Workload
# --------------------------------------------------

st.header("Analyst Workload")

st.caption("Workload for the 10 synthetic fraud analysts in FiFAR Team 1.")

analyst_workload = pd.DataFrame(api_get(f"/api/v1/scenarios/{capacity}/analysts"))

# --------------------------------------------------
# Analyst Workload Chart
# --------------------------------------------------

st.subheader("Human Review Distribution")

st.caption("Workload for the 10 fraud analysts in FiFAR Team 1.")

st.sidebar.caption("Evaluation team: Team 1 · 10 analysts")

workload_chart = analyst_workload.set_index("analyst")["assigned_alerts"]

st.bar_chart(workload_chart)


# --------------------------------------------------
# Analyst Workload Table
# --------------------------------------------------

analyst_display = analyst_workload.copy()

analyst_display["utilisation"] = analyst_display["utilisation"] * 100

analyst_display["accuracy"] = analyst_display["accuracy"] * 100

analyst_display["fraud_recall"] = analyst_display["fraud_recall"] * 100

st.dataframe(
    analyst_display[
        [
            "analyst",
            "assigned_alerts",
            "capacity",
            "utilisation",
            "accuracy",
            "fraud_recall",
            "average_cost",
        ]
    ],
    width="stretch",
    hide_index=True,
    column_config={
        "analyst": ("Analyst"),
        "assigned_alerts": ("Assigned Alerts"),
        "capacity": ("Capacity"),
        "utilisation": (
            st.column_config.NumberColumn(
                "Utilisation",
                format="%.1f%%",
            )
        ),
        "accuracy": (
            st.column_config.NumberColumn(
                "Accuracy",
                format="%.1f%%",
            )
        ),
        "fraud_recall": (
            st.column_config.NumberColumn(
                "Fraud Recall",
                format="%.1f%%",
            )
        ),
        "average_cost": (
            st.column_config.NumberColumn(
                "Avg. Decision Cost",
                format="%.4f",
            )
        ),
    },
)


# --------------------------------------------------
# Strategy Comparison
# --------------------------------------------------

st.header("Strategy Comparison")

st.caption(
    "Random and uncertainty deferral results represent the mean across 100 test runs."
)

strategy_data = api_get("/api/v1/strategies")

strategy_comparison = pd.DataFrame(strategy_data["strategies"])

best_strategy = strategy_data["best_strategy"]
best_average_cost = strategy_data["best_average_cost"]
relative_improvement = strategy_data["relative_improvement"]

comparison_cols = st.columns(3)

comparison_cols[0].metric(
    "Best Strategy",
    best_strategy,
)

comparison_cols[1].metric(
    "Best Average Cost",
    f"{best_average_cost:.4f}",
)

comparison_cols[2].metric(
    "Cost Reduction vs AI",
    f"{relative_improvement:.1%}",
)


# --------------------------------------------------
# Strategy Cost Chart
# --------------------------------------------------

strategy_chart_labels = {
    "AI Only": ("AI Only"),
    "Random Deferral": ("Random"),
    "Uncertainty Deferral": ("Uncertainty"),
    "Smart Analyst Routing": ("Smart Routing"),
    "Capacity-Aware FraudOps (100%)": ("Capacity-Aware"),
}

strategy_chart_data = strategy_comparison[
    [
        "strategy",
        "average_cost",
    ]
].copy()

strategy_chart_data["strategy"] = strategy_chart_data["strategy"].map(
    strategy_chart_labels
)

strategy_chart_data = strategy_chart_data.set_index("strategy")

st.bar_chart(strategy_chart_data)


# --------------------------------------------------
# Strategy Comparison Table
# --------------------------------------------------

strategy_display = strategy_comparison.copy()

strategy_display["human_review_rate"] = strategy_display["human_review_rate"] * 100

strategy_display["recall"] = strategy_display["recall"] * 100

strategy_display["fpr"] = strategy_display["fpr"] * 100

strategy_display["relative_cost_reduction_vs_ai"] = (
    strategy_display["relative_cost_reduction_vs_ai"] * 100
)

st.dataframe(
    strategy_display[
        [
            "strategy",
            "human_review_rate",
            "recall",
            "fpr",
            "average_cost",
            "relative_cost_reduction_vs_ai",
        ]
    ],
    width="stretch",
    hide_index=True,
    column_config={
        "strategy": ("Strategy"),
        "human_review_rate": (
            st.column_config.NumberColumn(
                "Human Review Rate",
                format="%.1f%%",
            )
        ),
        "recall": (
            st.column_config.NumberColumn(
                "Fraud Recall",
                format="%.1f%%",
            )
        ),
        "fpr": (
            st.column_config.NumberColumn(
                "False Positive Rate",
                format="%.1f%%",
            )
        ),
        "average_cost": (
            st.column_config.NumberColumn(
                "Average Cost",
                format="%.4f",
            )
        ),
        "relative_cost_reduction_vs_ai": (
            st.column_config.NumberColumn(
                "Cost Reduction vs AI",
                format="%.1f%%",
            )
        ),
    },
)


# --------------------------------------------------
# Capacity–Performance Trade-off
# --------------------------------------------------

st.subheader("Capacity–Performance Trade-off")

capacity_comparison = pd.DataFrame(api_get("/api/v1/capacity"))

capacity_chart = capacity_comparison[
    [
        "human_review_rate",
        "average_cost",
    ]
].copy()

capacity_chart["human_review_rate"] = capacity_chart["human_review_rate"] * 100

capacity_chart = capacity_chart.set_index("human_review_rate")

capacity_chart.index.name = "Human Review Rate (%)"

st.line_chart(capacity_chart)

st.caption(
    "Decision cost decreases as additional human-review capacity becomes available."
)


# --------------------------------------------------
# How FraudOps Works
# --------------------------------------------------

st.divider()

st.header("How FraudOps Works")

st.markdown(
    """
FraudOps is a capacity-aware Human-AI fraud alert
review system.

1. An AI model evaluates each fraud alert.
2. Alerts selected for human review are prioritised
   according to AI uncertainty.
3. A Smart Cost Router predicts which fraud analyst
   is most suitable for each alert.
4. Analyst capacity constraints determine whether
   the preferred analyst is available.
5. When required, FraudOps falls back to another
   available analyst or to the AI decision.

The objective is to minimise asymmetric fraud
decision cost while respecting limited human-review
resources.
"""
)
