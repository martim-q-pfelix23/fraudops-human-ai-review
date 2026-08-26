import numpy as np
import pandas as pd

from fraudops.routing import (
    predict_analyst_costs,
    select_preferred_analysts,
)


class DummyCostModel:
    def __init__(
        self,
        predictions,
    ):
        self.predictions = np.asarray(
            predictions,
            dtype=float,
        )

    def predict(
        self,
        X,
    ):
        assert len(X) == len(self.predictions)

        return self.predictions


def test_predict_analyst_costs():
    X = pd.DataFrame(
        {
            "feature": [
                1,
                2,
                3,
            ]
        },
        index=[
            "case_1",
            "case_2",
            "case_3",
        ],
    )

    models = {
        "analyst_a": DummyCostModel(
            [
                0.10,
                -0.20,
                0.30,
            ]
        ),
        "analyst_b": DummyCostModel(
            [
                0.20,
                0.15,
                0.05,
            ]
        ),
    }

    predicted_costs = predict_analyst_costs(
        models,
        X,
    )

    assert predicted_costs.shape == (
        3,
        2,
    )

    assert (
        predicted_costs.loc[
            "case_2",
            "analyst_a",
        ]
        == 0.0
    )

    assert np.isclose(
        predicted_costs.loc[
            "case_3",
            "analyst_b",
        ],
        0.05,
    )


def test_select_preferred_analysts():
    predicted_costs = pd.DataFrame(
        {
            "analyst_a": [
                0.10,
                0.30,
            ],
            "analyst_b": [
                0.20,
                0.05,
            ],
        },
        index=[
            "case_1",
            "case_2",
        ],
    )

    selected = select_preferred_analysts(predicted_costs)

    assert selected.loc["case_1"] == "analyst_a"

    assert selected.loc["case_2"] == "analyst_b"
