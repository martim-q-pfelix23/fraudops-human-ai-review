import numpy as np

from fraudops.evaluation import (
    evaluate_decisions,
    per_case_cost,
)


def test_per_case_cost():
    y_true = np.array([0, 0, 1, 1])

    predictions = np.array([0, 1, 0, 1])

    costs = per_case_cost(
        y_true,
        predictions,
    )

    expected = np.array(
        [
            0.0,
            0.057,
            1.0,
            0.0,
        ]
    )

    np.testing.assert_allclose(
        costs,
        expected,
    )


def test_evaluate_decisions():
    y_true = np.array([0, 0, 0, 1, 1])

    predictions = np.array([0, 1, 0, 0, 1])

    result = evaluate_decisions(
        y_true,
        predictions,
    )

    assert result["tn"] == 2
    assert result["fp"] == 1
    assert result["fn"] == 1
    assert result["tp"] == 1

    expected_total_cost = 0.057 + 1.0

    assert np.isclose(
        result["total_cost"],
        expected_total_cost,
    )

    assert np.isclose(
        result["average_cost"],
        expected_total_cost / 5,
    )


def test_perfect_predictions_have_zero_cost():
    y_true = np.array([0, 1, 0, 1])

    result = evaluate_decisions(
        y_true,
        y_true,
    )

    assert result["total_cost"] == 0.0
    assert result["average_cost"] == 0.0
    assert result["fp"] == 0
    assert result["fn"] == 0
