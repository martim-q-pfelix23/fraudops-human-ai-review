from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = PROJECT_ROOT / "data" / "processed" / "dashboard"


def test_dashboard_artifacts_are_versioned():
    expected_files = {
        "analyst_capacities.csv",
        "capacity_results.csv",
        "final_strategy_results.csv",
        "test_decisions.parquet",
    }

    existing_files = {path.name for path in DASHBOARD_DIR.iterdir() if path.is_file()}

    assert expected_files <= existing_files


def test_dashboard_summary_scenarios_are_complete():
    capacity_results = pd.read_csv(DASHBOARD_DIR / "capacity_results.csv")

    assert set(capacity_results["scenario"]) == {
        "100%",
        "75%",
        "50%",
        "25%",
        "10%",
        "AI Only",
    }
