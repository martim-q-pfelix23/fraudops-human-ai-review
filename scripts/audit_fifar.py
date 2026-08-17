from pathlib import Path

import pandas as pd


DATA_DIR = Path("data/raw/FiFAR")

ALERTS_PATH = DATA_DIR / "alert_data/processed_data/alerts.parquet"
EXPERT_PREDICTIONS_PATH = (
    DATA_DIR / "synthetic_experts/expert_predictions.parquet"
)

TRAIN_DIR = DATA_DIR / "testbed/train_alert/shuffle_1#team_1"
TEST_DIR = DATA_DIR / "testbed/test/testsize#team_1-hom"


def main() -> None:
    alerts = pd.read_parquet(ALERTS_PATH)
    expert_predictions = pd.read_parquet(EXPERT_PREDICTIONS_PATH)

    train = pd.read_parquet(TRAIN_DIR / "train.parquet")

    train_batches = pd.read_csv(TRAIN_DIR / "batches.csv")
    train_capacity = pd.read_csv(TRAIN_DIR / "capacity.csv")

    test_batches = pd.read_csv(TEST_DIR / "batches.csv")
    test_capacity = pd.read_csv(TEST_DIR / "capacity.csv")

    # ------------------------------------------------------------------
    # Alerts
    # ------------------------------------------------------------------
    print("\n=== ALERTS ===")
    print(f"Shape: {alerts.shape}")
    print(f"Index name: {alerts.index.name}")
    print(f"Unique case IDs: {alerts.index.nunique():,}")

    print("\nTarget distribution:")
    target_counts = alerts["fraud_bool"].value_counts().sort_index()
    print(target_counts)

    print("\nTarget distribution (%):")
    print(
        alerts["fraud_bool"]
        .value_counts(normalize=True)
        .sort_index()
        .mul(100)
        .round(2)
    )

    print("\nAlerts by month:")
    print(alerts["month"].value_counts().sort_index())

    print("\nModel score summary:")
    print(
        alerts["model_score"]
        .quantile([0, 0.01, 0.25, 0.50, 0.75, 0.95, 0.99, 1])
    )

    print("\nMissing values:")
    missing = alerts.isna().sum()
    print(missing[missing > 0].sort_values(ascending=False))

    print("\nCategorical columns:")
    print(
        alerts.select_dtypes(include=["object", "category"])
        .columns.tolist()
    )

    # ------------------------------------------------------------------
    # Experts
    # ------------------------------------------------------------------
    print("\n=== EXPERT PREDICTIONS ===")
    print(f"Shape: {expert_predictions.shape}")
    print(f"Index name: {expert_predictions.index.name}")

    print(
        "Same case IDs as alerts:",
        expert_predictions.index.equals(alerts.index),
    )

    unique_predictions = pd.unique(
        expert_predictions.to_numpy().ravel()
    )
    print("Prediction values:", sorted(unique_predictions.tolist()))

    # Expert accuracy against ground truth
    expert_accuracy = (
        expert_predictions.eq(alerts["fraud_bool"], axis=0)
        .mean()
        .sort_values()
    )

    print("\nExpert accuracy summary:")
    print(expert_accuracy.describe())

    print("\nFive lowest-accuracy experts:")
    print(expert_accuracy.head())

    print("\nFive highest-accuracy experts:")
    print(expert_accuracy.tail())

    # ------------------------------------------------------------------
    # Training scenario
    # ------------------------------------------------------------------
    print("\n=== TRAIN SCENARIO ===")
    print(f"Shape: {train.shape}")
    print(f"Batches: {train['batch'].nunique()}")
    print(f"Assignments observed: {train['assignment'].nunique()}")

    print("\nAnalysts used:")
    print(sorted(train["assignment"].dropna().unique().tolist()))

    print("\nAssignment counts:")
    print(train["assignment"].value_counts())

    print("\nDecision values:")
    print(train["decision"].value_counts(dropna=False))

    print("\nAlerts per batch:")
    print(train["batch"].value_counts().sort_index())

    # Verify that the observed training decision corresponds
    # to the assigned expert prediction.
    expected_decisions = pd.Series(index=train.index, dtype=float)

    for expert_id in train["assignment"].dropna().unique():
        mask = train["assignment"] == expert_id
        case_ids = train.index[mask]

        expected_decisions.loc[case_ids] = (
            expert_predictions.loc[case_ids, expert_id]
        )

    decision_match = (
        expected_decisions == train["decision"]
    ).mean()

    print(
        "\nObserved decision matches assigned expert prediction:",
        f"{decision_match:.4f}",
    )

    # ------------------------------------------------------------------
    # Capacity
    # ------------------------------------------------------------------
    print("\n=== TRAIN CAPACITY ===")

    train_capacity_expert_cols = [
        col
        for col in train_capacity.columns
        if col.startswith("standard#")
    ]

    active_train_experts = [
        col
        for col in train_capacity_expert_cols
        if train_capacity[col].sum() > 0
    ]

    print(f"Active experts: {len(active_train_experts)}")
    print(active_train_experts)

    print("\nTotal human capacity by batch:")
    print(
        train_capacity[active_train_experts]
        .sum(axis=1)
        .to_string(index=False)
    )

    print("\n=== TEST CAPACITY ===")

    test_capacity_expert_cols = [
        col
        for col in test_capacity.columns
        if col.startswith("standard#")
    ]

    active_test_experts = [
        col
        for col in test_capacity_expert_cols
        if test_capacity[col].sum() > 0
    ]

    print(f"Active experts: {len(active_test_experts)}")
    print(active_test_experts)

    print(
        "Total human capacity:",
        int(test_capacity[active_test_experts].sum(axis=1).iloc[0]),
    )

    print("Test batch size:", int(test_capacity["batch_size"].iloc[0]))

    # ------------------------------------------------------------------
    # Train / Test consistency
    # ------------------------------------------------------------------
    print("\n=== TRAIN / TEST SPLIT ===")

    train_ids = set(train.index)
    test_ids = set(test_batches["case_id"])
    alert_ids = set(alerts.index)

    print(f"Train cases: {len(train_ids):,}")
    print(f"Test cases: {len(test_ids):,}")
    print(f"Train/Test overlap: {len(train_ids & test_ids):,}")
    print(f"Train + Test union: {len(train_ids | test_ids):,}")

    print(
        "Union equals complete alert population:",
        train_ids | test_ids == alert_ids,
    )


if __name__ == "__main__":
    main()