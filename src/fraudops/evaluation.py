import numpy as np
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

DEFAULT_FP_COST = 0.057
DEFAULT_FN_COST = 1.0


def per_case_cost(
    y_true,
    predictions,
    fp_cost=DEFAULT_FP_COST,
    fn_cost=DEFAULT_FN_COST,
):
    """Return the decision cost for each prediction."""

    y_true = np.asarray(y_true)
    predictions = np.asarray(predictions)

    return np.where(
        ((y_true == 0) & (predictions == 1)),
        fp_cost,
        np.where(
            ((y_true == 1) & (predictions == 0)),
            fn_cost,
            0.0,
        ),
    )


def evaluate_decisions(
    y_true,
    predictions,
    fp_cost=DEFAULT_FP_COST,
    fn_cost=DEFAULT_FN_COST,
):
    """Evaluate binary fraud decisions under asymmetric cost."""

    y_true = np.asarray(y_true)
    predictions = np.asarray(predictions)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    total_cost = fp_cost * fp + fn_cost * fn

    return {
        "tp": int(tp),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "precision": precision_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "recall": recall_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "f1": f1_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "fpr": (fp / (fp + tn) if fp + tn > 0 else 0.0),
        "fnr": (fn / (fn + tp) if fn + tp > 0 else 0.0),
        "total_cost": float(total_cost),
        "average_cost": float(total_cost / len(y_true)),
    }
