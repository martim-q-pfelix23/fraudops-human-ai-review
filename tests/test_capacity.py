import numpy as np
import pandas as pd

from fraudops.capacity import (
    allocate_capacity_by_share,
    capacity_aware_allocation,
)


def test_allocate_capacity_by_share_preserves_total():
    shares = pd.Series(
        {
            "analyst_a": 0.5,
            "analyst_b": 0.3,
            "analyst_c": 0.2,
        }
    )

    capacities = allocate_capacity_by_share(
        shares,
        total_capacity=7,
    )

    assert capacities.sum() == 7

    assert (capacities >= 0).all()


def test_capacity_allocator_uses_fallback():
    case_ids = pd.Index(
        [
            "case_1",
            "case_2",
            "case_3",
        ]
    )

    ai_predictions = np.array(
        [
            0,
            0,
            0,
        ]
    )

    predicted_costs = pd.DataFrame(
        {
            "analyst_a": [
                0.10,
                0.10,
                0.20,
            ],
            "analyst_b": [
                0.20,
                0.20,
                0.10,
            ],
        },
        index=case_ids,
    )

    capacities = pd.Series(
        {
            "analyst_a": 1,
            "analyst_b": 1,
        }
    )

    allocation_order = pd.Index(
        [
            "case_1",
            "case_2",
            "case_3",
        ]
    )

    expert_predictions = pd.DataFrame(
        {
            "analyst_a": [
                1,
                0,
                0,
            ],
            "analyst_b": [
                0,
                1,
                1,
            ],
        },
        index=case_ids,
    )

    result = capacity_aware_allocation(
        case_ids=case_ids,
        ai_predictions=(ai_predictions),
        predicted_analyst_costs=(predicted_costs),
        capacities=capacities,
        allocation_order=(allocation_order),
        expert_predictions=(expert_predictions),
    )

    assignments = result["assignments"]

    assert assignments.loc["case_1"] == "analyst_a"

    assert assignments.loc["case_2"] == "analyst_b"

    assert assignments.loc["case_3"] == "AI"

    assert result["assignment_rank"].loc["case_1"] == 1

    assert result["assignment_rank"].loc["case_2"] == 2

    np.testing.assert_array_equal(
        result["predictions"],
        np.array(
            [
                1,
                1,
                0,
            ]
        ),
    )

    assert (result["remaining_capacity"] == 0).all()


def test_full_capacity_preserves_preferred_assignments():
    case_ids = pd.Index(
        [
            "case_1",
            "case_2",
            "case_3",
        ]
    )

    ai_predictions = np.array(
        [
            0,
            0,
            0,
        ]
    )

    predicted_costs = pd.DataFrame(
        {
            "analyst_a": [
                0.10,
                0.10,
                0.30,
            ],
            "analyst_b": [
                0.20,
                0.20,
                0.05,
            ],
        },
        index=case_ids,
    )

    capacities = pd.Series(
        {
            "analyst_a": 2,
            "analyst_b": 1,
        }
    )

    expert_predictions = pd.DataFrame(
        {
            "analyst_a": [
                1,
                1,
                0,
            ],
            "analyst_b": [
                0,
                0,
                1,
            ],
        },
        index=case_ids,
    )

    result = capacity_aware_allocation(
        case_ids=case_ids,
        ai_predictions=(ai_predictions),
        predicted_analyst_costs=(predicted_costs),
        capacities=capacities,
        allocation_order=(case_ids),
        expert_predictions=(expert_predictions),
    )

    expected_assignments = pd.Series(
        [
            "analyst_a",
            "analyst_a",
            "analyst_b",
        ],
        index=case_ids,
        name="assignment",
        dtype=object,
    )

    pd.testing.assert_series_equal(
        result["assignments"],
        expected_assignments,
    )

    assert (result["assignment_rank"] == 1).all()
