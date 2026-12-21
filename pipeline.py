"""Inference pipeline: rebuilds the notebook's feature matrix from raw inputs.

Order of operations matches the source notebook exactly:
numeric imputation (mean when |skew| <= 0.5, else median) -> categorical
most-frequent imputation -> ordinal encoding of RainToday -> one-hot encoding
of the five categorical columns -> RobustScaler over every numeric column.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

CATEGORICAL_COLUMNS = ["Location", "WindGustDir", "WindDir9am", "WindDir3pm", "RainToday"]


def _repair_imputers(prep: dict) -> None:
    """Make pickled imputers tolerant of scikit-learn version differences.

    scikit-learn stores the imputation dtype in a private attribute whose name
    has changed between releases, so a pipeline pickled with one version can
    fail to transform under another. Rebuild it from statistics_ when missing.
    """
    groups = (
        prep.get("numeric_imputers") or {},
        prep.get("categorical_imputers") or {},
    )
    for group in groups:
        for imputer in group.values():
            if not hasattr(imputer, "_fill_dtype"):
                stats = getattr(imputer, "statistics_", None)
                if stats is not None:
                    imputer._fill_dtype = np.asarray(stats).dtype


def build_feature_frame(values: dict, prep: dict) -> pd.DataFrame:
    """Turn one raw observation into the exact 116-column matrix the models saw."""
    _repair_imputers(prep)
    row = dict(values)
    cloud_am, cloud_pm = row.get("Cloud9am"), row.get("Cloud3pm")
    if pd.isna(cloud_am) or pd.isna(cloud_pm):
        row["AvgCloud"] = np.nan
    else:
        row["AvgCloud"] = (float(cloud_am) + float(cloud_pm)) / 2
    frame = pd.DataFrame([row])

    for column in prep["numeric_columns"]:
        frame[column] = prep["numeric_imputers"][column].transform(frame[[column]]).ravel()

    for column in prep["categorical_columns"]:
        frame[column] = prep["categorical_imputers"][column].transform(frame[[column]]).ravel()

    frame[["RainToday"]] = prep["rain_today_ordinal_encoder"].transform(frame[["RainToday"]])

    encoded = prep["onehot_encoder"].transform(frame[CATEGORICAL_COLUMNS])
    encoded = pd.DataFrame(
        encoded,
        columns=prep["onehot_encoder"].get_feature_names_out(CATEGORICAL_COLUMNS),
        index=frame.index,
    )
    frame = pd.concat([frame.drop(columns=CATEGORICAL_COLUMNS), encoded], axis=1)

    scaled = frame.select_dtypes(include="number").columns
    frame[scaled] = prep["scaler"].transform(frame[scaled])

    return frame.reindex(columns=prep["feature_columns"], fill_value=0.0)


def risk_band(probability: float) -> tuple[str, str]:
    """Return (label, tone) for a rain probability."""
    if probability < 0.30:
        return "Low risk", "low"
    if probability < 0.60:
        return "Moderate risk", "medium"
    return "High risk", "high"
