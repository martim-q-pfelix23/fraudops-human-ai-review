from pathlib import Path

import pandas as pd
import streamlit as st


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "dashboard"
)

st.set_page_config(
    page_title="FraudOps",
    page_icon="🔎",
    layout="wide",
)


# --------------------------------------------------
# Data
# --------------------------------------------------

@st.cache_data
def load_dashboard_data():
    strategy_results = pd.read_csv(
        DATA_DIR
        / "final_strategy_results.csv"
    )

    capacity_results = pd.read_csv(
        DATA_DIR
        / "capacity_results.csv"
    )

    analyst_capacities = pd.read_csv(
        DATA_DIR
        / "analyst_capacities.csv"
    )

    decisions = pd.read_parquet(
        DATA_DIR
        / "test_decisions.parquet"
    )

    return (
        strategy_results,
        capacity_results,
        analyst_capacities,
        decisions,
    )


(
    strategy_results,
    capacity_results,
    analyst_capacities,
    decisions,
) = load_dashboard_data()


# --------------------------------------------------
# Header
# --------------------------------------------------

st.title(
    "FraudOps"
)

st.caption(
    "Capacity-aware Human-AI fraud alert review"
)


# --------------------------------------------------
# Scenario Selection
# --------------------------------------------------

scenario_order = [
    "100%",
    "75%",
    "50%",
    "25%",
    "10%",
]

selected_scenario = st.sidebar.selectbox(
    "Human review capacity",
    options=scenario_order,
    index=0,
)

scenario_data = (
    decisions.loc[
        decisions["scenario"]
        == selected_scenario
    ]
    .copy()
)


# --------------------------------------------------
# Operations KPIs
# --------------------------------------------------

alerts_processed = len(
    scenario_data
)

human_reviews = int(
    scenario_data[
        "human_reviewed"
    ].sum()
)

ai_decisions = (
    alerts_processed
    - human_reviews
)

frauds_detected = int(
    (
        (
            scenario_data[
                "fraud_bool"
            ] == 1
        )
        & (
            scenario_data[
                "final_prediction"
            ] == 1
        )
    ).sum()
)

frauds_missed = int(
    (
        (
            scenario_data[
                "fraud_bool"
            ] == 1
        )
        & (
            scenario_data[
                "final_prediction"
            ] == 0
        )
    ).sum()
)

false_positives = int(
    (
        (
            scenario_data[
                "fraud_bool"
            ] == 0
        )
        & (
            scenario_data[
                "final_prediction"
            ] == 1
        )
    ).sum()
)

decision_cost = float(
    scenario_data[
        "decision_cost"
    ].sum()
)

ai_total_cost = float(
    capacity_results.loc[
        capacity_results[
            "scenario"
        ] == "AI Only",
        "total_cost",
    ].iloc[0]
)

cost_change_vs_ai = (
    decision_cost
    - ai_total_cost
) / ai_total_cost


# --------------------------------------------------
# Operations Overview
# --------------------------------------------------

st.header(
    "Operations Overview"
)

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
    f"{human_reviews / alerts_processed:.1%}",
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
    delta=(
        f"{cost_change_vs_ai:+.1%} vs AI"
    ),
    delta_color="inverse",
)


# --------------------------------------------------
# Analyst Workload
# --------------------------------------------------

st.header(
    "Analyst Workload"
)

scenario_capacities = (
    analyst_capacities.loc[
        analyst_capacities[
            "scenario"
        ] == selected_scenario
    ]
    .copy()
)

human_data = (
    scenario_data.loc[
        scenario_data[
            "human_reviewed"
        ]
    ]
    .copy()
)

human_data[
    "is_fraud"
] = (
    human_data[
        "fraud_bool"
    ] == 1
).astype(int)

human_data[
    "fraud_detected"
] = (
    (
        human_data[
            "fraud_bool"
        ] == 1
    )
    & (
        human_data[
            "final_prediction"
        ] == 1
    )
).astype(int)

analyst_workload = (
    human_data
    .groupby(
        "assignment"
    )
    .agg(
        assigned_alerts=(
            "case_id",
            "count",
        ),
        average_cost=(
            "decision_cost",
            "mean",
        ),
        accuracy=(
            "correct",
            "mean",
        ),
        fraud_cases=(
            "is_fraud",
            "sum",
        ),
        frauds_detected=(
            "fraud_detected",
            "sum",
        ),
    )
    .reset_index()
    .rename(
        columns={
            "assignment": "analyst",
        }
    )
)

analyst_workload = (
    analyst_workload
    .merge(
        scenario_capacities[
            [
                "analyst",
                "capacity",
            ]
        ],
        on="analyst",
        how="left",
    )
)

analyst_workload[
    "utilisation"
] = (
    analyst_workload[
        "assigned_alerts"
    ]
    / analyst_workload[
        "capacity"
    ]
)

analyst_workload[
    "fraud_recall"
] = (
    analyst_workload[
        "frauds_detected"
    ]
    / analyst_workload[
        "fraud_cases"
    ].replace(
        0,
        float("nan"),
    )
)

analyst_workload = (
    analyst_workload
    .sort_values(
        "assigned_alerts",
        ascending=False,
    )
)


# --------------------------------------------------
# Analyst Workload Chart
# --------------------------------------------------

st.subheader(
    "Human Review Distribution"
)

st.caption(
    "Workload for the 10 fraud analysts in FiFAR Team 1."
)

st.sidebar.caption(
    "Evaluation team: Team 1 · 10 analysts"
)

workload_chart = (
    analyst_workload
    .set_index(
        "analyst"
    )[
        "assigned_alerts"
    ]
)

st.bar_chart(
    workload_chart
)


# --------------------------------------------------
# Analyst Workload Table
# --------------------------------------------------

analyst_display = (
    analyst_workload.copy()
)

analyst_display[
    "utilisation"
] = (
    analyst_display[
        "utilisation"
    ] * 100
)

analyst_display[
    "accuracy"
] = (
    analyst_display[
        "accuracy"
    ] * 100
)

analyst_display[
    "fraud_recall"
] = (
    analyst_display[
        "fraud_recall"
    ] * 100
)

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
        "analyst": (
            "Analyst"
        ),

        "assigned_alerts": (
            "Assigned Alerts"
        ),

        "capacity": (
            "Capacity"
        ),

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

st.header(
    "Strategy Comparison"
)

st.caption(
    "Random and uncertainty deferral results "
    "represent the mean across 100 test runs."
)

strategy_order = [
    "AI Only",
    "Random Deferral",
    "Uncertainty Deferral",
    "Smart Analyst Routing",
    "Capacity-Aware FraudOps (100%)",
]

strategy_comparison = (
    strategy_results
    .set_index(
        "strategy"
    )
    .reindex(
        strategy_order
    )
    .reset_index()
)


# --------------------------------------------------
# Strategy Comparison KPIs
# --------------------------------------------------

best_strategy_row = (
    strategy_comparison
    .sort_values(
        "average_cost"
    )
    .iloc[0]
)

ai_average_cost = float(
    strategy_comparison.loc[
        strategy_comparison[
            "strategy"
        ] == "AI Only",
        "average_cost",
    ].iloc[0]
)

best_average_cost = float(
    best_strategy_row[
        "average_cost"
    ]
)

relative_improvement = (
    ai_average_cost
    - best_average_cost
) / ai_average_cost

comparison_cols = st.columns(3)

comparison_cols[0].metric(
    "Best Strategy",
    best_strategy_row[
        "strategy"
    ],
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
    "AI Only": (
        "AI Only"
    ),
    "Random Deferral": (
        "Random"
    ),
    "Uncertainty Deferral": (
        "Uncertainty"
    ),
    "Smart Analyst Routing": (
        "Smart Routing"
    ),
    "Capacity-Aware FraudOps (100%)": (
        "Capacity-Aware"
    ),
}

strategy_chart_data = (
    strategy_comparison[
        [
            "strategy",
            "average_cost",
        ]
    ]
    .copy()
)

strategy_chart_data[
    "strategy"
] = (
    strategy_chart_data[
        "strategy"
    ]
    .map(
        strategy_chart_labels
    )
)

strategy_chart_data = (
    strategy_chart_data
    .set_index(
        "strategy"
    )
)

st.bar_chart(
    strategy_chart_data
)


# --------------------------------------------------
# Strategy Comparison Table
# --------------------------------------------------

strategy_display = (
    strategy_comparison.copy()
)

strategy_display[
    "human_review_rate"
] = (
    strategy_display[
        "human_review_rate"
    ] * 100
)

strategy_display[
    "recall"
] = (
    strategy_display[
        "recall"
    ] * 100
)

strategy_display[
    "fpr"
] = (
    strategy_display[
        "fpr"
    ] * 100
)

strategy_display[
    "relative_cost_reduction_vs_ai"
] = (
    strategy_display[
        "relative_cost_reduction_vs_ai"
    ] * 100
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
        "strategy": (
            "Strategy"
        ),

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

st.subheader(
    "Capacity–Performance Trade-off"
)

capacity_order = [
    "AI Only",
    "10%",
    "25%",
    "50%",
    "75%",
    "100%",
]

capacity_comparison = (
    capacity_results
    .set_index(
        "scenario"
    )
    .reindex(
        capacity_order
    )
    .reset_index()
)

capacity_chart = (
    capacity_comparison[
        [
            "human_review_rate",
            "average_cost",
        ]
    ]
    .copy()
)

capacity_chart[
    "human_review_rate"
] = (
    capacity_chart[
        "human_review_rate"
    ] * 100
)

capacity_chart = (
    capacity_chart
    .set_index(
        "human_review_rate"
    )
)

capacity_chart.index.name = (
    "Human Review Rate (%)"
)

st.line_chart(
    capacity_chart
)

st.caption(
    "Decision cost decreases as additional "
    "human-review capacity becomes available."
)


# --------------------------------------------------
# How FraudOps Works
# --------------------------------------------------

st.divider()

st.header(
    "How FraudOps Works"
)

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