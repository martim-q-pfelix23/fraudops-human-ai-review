import numpy as np
import pandas as pd


def allocate_capacity_by_share(
    capacity_shares,
    total_capacity,
):
    """
    Convert analyst capacity shares into integer capacities
    while preserving the requested total capacity.
    """

    capacity_shares = pd.Series(
        capacity_shares,
        dtype=float,
    )

    raw_capacities = capacity_shares * total_capacity

    capacities = np.floor(raw_capacities).astype(int)

    remaining_slots = int(total_capacity) - int(capacities.sum())

    if remaining_slots > 0:
        fractional_parts = raw_capacities - np.floor(raw_capacities)

        analysts_to_increment = fractional_parts.sort_values(ascending=False).index[
            :remaining_slots
        ]

        capacities.loc[analysts_to_increment] += 1

    if capacities.sum() != total_capacity:
        raise RuntimeError(
            "Capacity allocation does not match requested total capacity."
        )

    return capacities


def capacity_aware_allocation(
    case_ids,
    ai_predictions,
    predicted_analyst_costs,
    capacities,
    allocation_order,
    expert_predictions,
):
    """
    Allocate human-reviewed alerts under analyst-specific capacity.

    Allocation occurs in two stages:

    1. preferred analyst assignments are reserved first;
    2. overflow cases are routed to the next-best analyst with
       remaining capacity.

    Alerts outside the human-review budget retain the AI decision.
    """

    case_ids = pd.Index(case_ids)

    final_predictions = np.asarray(ai_predictions).copy()

    position_lookup = pd.Series(
        np.arange(len(case_ids)),
        index=case_ids,
    )

    capacities = pd.Series(capacities).copy().astype(int)

    remaining_capacity = capacities.copy()

    assignments = pd.Series(
        "AI",
        index=case_ids,
        dtype=object,
        name="assignment",
    )

    preferred_analysts = pd.Series(
        None,
        index=case_ids,
        dtype=object,
        name="preferred_analyst",
    )

    assignment_rank = pd.Series(
        pd.NA,
        index=case_ids,
        dtype="Int64",
        name="assignment_rank",
    )

    total_human_capacity = int(capacities.sum())

    if total_human_capacity > len(allocation_order):
        raise ValueError("Human capacity exceeds the number of candidate alerts.")

    human_case_ids = pd.Index(allocation_order[:total_human_capacity])

    human_preferred = predicted_analyst_costs.loc[human_case_ids].idxmin(axis=1)

    preferred_analysts.loc[human_case_ids] = human_preferred

    overflow_cases = []

    # --------------------------------------------------
    # Stage 1: preferred assignments
    # --------------------------------------------------

    for analyst in capacities.index:
        analyst_preferred_cases = human_case_ids[
            human_preferred.reindex(human_case_ids).to_numpy() == analyst
        ]

        analyst_capacity = int(capacities.loc[analyst])

        preferred_assigned_cases = analyst_preferred_cases[:analyst_capacity]

        overflow = analyst_preferred_cases[analyst_capacity:]

        for case_id in preferred_assigned_cases:
            assignments.loc[case_id] = analyst

            assignment_rank.loc[case_id] = 1

            remaining_capacity.loc[analyst] -= 1

        overflow_cases.extend(overflow.tolist())

    # --------------------------------------------------
    # Stage 2: fallback assignments
    # --------------------------------------------------

    overflow_case_set = set(overflow_cases)

    overflow_cases = [
        case_id for case_id in human_case_ids if case_id in overflow_case_set
    ]

    for case_id in overflow_cases:
        analyst_ranking = (
            predicted_analyst_costs.loc[case_id]
            .sort_values(ascending=True)
            .index.tolist()
        )

        selected_analyst = None
        selected_rank = None

        for rank, analyst in enumerate(
            analyst_ranking,
            start=1,
        ):
            if remaining_capacity.loc[analyst] > 0:
                selected_analyst = analyst

                selected_rank = rank

                break

        if selected_analyst is None:
            raise RuntimeError(
                "Human-reviewed alert could not "
                "be assigned despite the declared "
                "human-review capacity."
            )

        assignments.loc[case_id] = selected_analyst

        assignment_rank.loc[case_id] = selected_rank

        remaining_capacity.loc[selected_analyst] -= 1

    # --------------------------------------------------
    # Simulate human decisions
    # --------------------------------------------------

    human_assignments = assignments.loc[human_case_ids]

    if (human_assignments == "AI").any():
        raise RuntimeError(
            "At least one selected human-review case was not assigned to an analyst."
        )

    for case_id, analyst in human_assignments.items():
        position = int(position_lookup.loc[case_id])

        final_predictions[position] = expert_predictions.loc[
            case_id,
            analyst,
        ]

    return {
        "predictions": (final_predictions),
        "assignments": (assignments),
        "preferred_analysts": (preferred_analysts),
        "assignment_rank": (assignment_rank),
        "remaining_capacity": (remaining_capacity),
        "human_case_ids": (human_case_ids),
    }
