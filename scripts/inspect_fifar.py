from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import yaml


DATA_DIR = Path("data/raw/FiFAR")

ALERTS_PATH = DATA_DIR / "alert_data/processed_data/alerts.parquet"
SCORES_PATH = DATA_DIR / "alert_data/processed_data/BAF_alert_model_score.parquet"

EXPERT_DIR = DATA_DIR / "synthetic_experts"
EXPERT_PREDICTIONS_PATH = EXPERT_DIR / "expert_predictions.parquet"
EXPERT_PARAMETERS_PATH = EXPERT_DIR / "expert_parameters.parquet"
PROB_ERROR_PATH = EXPERT_DIR / "prob_of_error.parquet"
EXPERT_IDS_PATH = EXPERT_DIR / "expert_ids.yaml"

TRAIN_SCENARIO = DATA_DIR / "testbed/train_alert/shuffle_1#team_1"
TEST_SCENARIO = DATA_DIR / "testbed/test/testsize#team_1-hom"


def inspect_parquet(path: Path) -> None:
    parquet = pq.ParquetFile(path)

    print(f"\n{'=' * 80}")
    print(path)
    print(f"Rows: {parquet.metadata.num_rows:,}")
    print(f"Columns: {parquet.metadata.num_columns}")
    print("Schema:")
    print(parquet.schema_arrow)


def main() -> None:
    # Main FiFAR tables
    for path in [
        ALERTS_PATH,
        SCORES_PATH,
        EXPERT_PREDICTIONS_PATH,
        EXPERT_PARAMETERS_PATH,
        PROB_ERROR_PATH,
        TRAIN_SCENARIO / "train.parquet",
    ]:
        inspect_parquet(path)

    # Expert IDs
    print(f"\n{'=' * 80}")
    print(EXPERT_IDS_PATH)

    with EXPERT_IDS_PATH.open() as file:
        expert_ids = yaml.safe_load(file)

    print(expert_ids)

    # Example training capacity configuration
    print(f"\n{'=' * 80}")
    print("TRAIN BATCHES")
    print(pd.read_csv(TRAIN_SCENARIO / "batches.csv").head())

    print("\nTRAIN CAPACITY")
    print(pd.read_csv(TRAIN_SCENARIO / "capacity.csv").head())

    # Example testing capacity configuration
    print(f"\n{'=' * 80}")
    print("TEST BATCHES")
    print(pd.read_csv(TEST_SCENARIO / "batches.csv").head())

    print("\nTEST CAPACITY")
    print(pd.read_csv(TEST_SCENARIO / "capacity.csv").head())


if __name__ == "__main__":
    main()