import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

DEFAULT_RANDOM_STATE = 42


def train_analyst_cost_models(
    analyst_history,
    feature_columns,
    categorical_features,
    category_reference,
    analyst_column="assignment",
    cost_column="decision_cost",
    random_state=DEFAULT_RANDOM_STATE,
):
    """
    Train one decision-cost model per analyst.

    Each model learns the expected decision cost for the
    analyst using only historical cases assigned to that analyst.
    """

    analysts = sorted(analyst_history[analyst_column].dropna().unique())

    analyst_cost_models = {}

    for analyst in analysts:
        analyst_data = analyst_history.loc[
            analyst_history[analyst_column] == analyst
        ].copy()

        X_analyst = analyst_data[feature_columns].copy()

        y_analyst_cost = analyst_data[cost_column].copy()

        for column in categorical_features:
            categories = category_reference[column].astype("category").cat.categories

            categorical_dtype = pd.CategoricalDtype(categories=categories)

            X_analyst[column] = X_analyst[column].astype(categorical_dtype)

        model = LGBMRegressor(
            objective="regression",
            n_estimators=150,
            learning_rate=0.03,
            num_leaves=15,
            max_depth=-1,
            min_child_samples=50,
            reg_lambda=1.0,
            random_state=random_state,
            n_jobs=-1,
            verbosity=-1,
        )

        model.fit(
            X_analyst,
            y_analyst_cost,
            categorical_feature=(categorical_features),
        )

        analyst_cost_models[analyst] = model

    return analyst_cost_models


def predict_analyst_costs(
    analyst_cost_models,
    X,
):
    """
    Predict decision cost for every case-analyst combination.

    Negative regression predictions are clipped to zero because
    realised decision cost cannot be negative.
    """

    predicted_costs = pd.DataFrame(
        index=X.index,
        columns=sorted(analyst_cost_models),
        dtype=float,
    )

    for analyst, model in analyst_cost_models.items():
        predicted_costs[analyst] = np.clip(
            model.predict(X),
            0.0,
            None,
        )

    return predicted_costs


def select_preferred_analysts(
    predicted_analyst_costs,
):
    """
    Select the analyst with minimum predicted decision cost
    for each alert.
    """

    return predicted_analyst_costs.idxmin(axis=1)
