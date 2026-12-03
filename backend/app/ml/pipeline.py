"""Single sklearn Pipeline shared by training, evaluation and inference.

Raw appointment rows go in; the same fitted preprocessing (imputation,
derived features and one-hot encoding) is applied at train and serve time.
This removes the previous train/serve skew caused by separate ``get_dummies``
calls.
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

from app.ml.features import CATEGORICAL, DERIVED, NUMERIC, add_features

NUMERIC_FEATURES = NUMERIC + ["month"]
CATEGORICAL_FEATURES = CATEGORICAL + DERIVED

#: Feature columns expected as raw pipeline input. ``slot_start`` is required
#: by ``add_features``; the remaining fields are defaults when unavailable.
RAW_FEATURES = ["slot_start"] + NUMERIC + CATEGORICAL + ["month"]


def build_pipeline(seed: int = 42) -> Pipeline:
    """Create an unfitted preprocessing + RandomForest pipeline."""
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median"))])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    preprocessor = ColumnTransformer(
        [
            ("num", numeric, NUMERIC_FEATURES),
            ("cat", categorical, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return Pipeline([
        ("features", FunctionTransformer(add_features, validate=False)),
        ("prep", preprocessor),
        ("clf", RandomForestClassifier(
            n_estimators=300,
            max_depth=10,
            min_samples_leaf=5,
            class_weight="balanced",
            random_state=seed,
            n_jobs=-1,
        )),
    ])


def fit_feature_columns(pipeline: Pipeline) -> list[str]:
    """Feature names after preprocessing, for artifact alignment checks."""
    return list(pipeline.named_steps["prep"].get_feature_names_out())


def raw_frame(df):
    """Select/pad raw columns before passing a dataframe to the pipeline."""
    import pandas as pd

    out = df.copy()
    for column in RAW_FEATURES:
        if column not in out.columns:
            if column in NUMERIC_FEATURES:
                out[column] = 0
            else:
                out[column] = "Unknown"
    if "slot_start" not in out.columns:
        out["slot_start"] = pd.NaT
    return out[RAW_FEATURES]
