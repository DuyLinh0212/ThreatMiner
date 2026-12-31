import time
import numpy as np
import polars as pl
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

from app.core.enums import BaselineModelType
from app.core.feature_catalog import is_benign_label


def _prepare_feature_matrix(
    df: pl.DataFrame,
    selected_features: list[str],
) -> tuple[dict[str, np.ndarray], list[str], list[str]]:
    numeric_cols: list[str] = []
    categorical_cols: list[str] = []
    columns_map: dict[str, np.ndarray] = {}

    for col in selected_features:
        if col not in df.columns:
            continue
        series = df[col]
        if series.dtype.is_numeric() and col != "handshake_state":
            arr = series.cast(pl.Float64, strict=False).to_numpy().astype(np.float64, copy=True)
            arr[~np.isfinite(arr)] = np.nan
            columns_map[col] = arr
            numeric_cols.append(col)
        else:
            vals = series.cast(pl.Utf8).fill_null("Unknown").to_numpy()
            columns_map[col] = vals
            categorical_cols.append(col)

    return columns_map, numeric_cols, categorical_cols


def _compute_attack_binary_metrics(
    y_true: np.ndarray, y_pred: np.ndarray
) -> tuple[float, float, float, float]:
    true_attack = np.array([0 if is_benign_label(str(v)) else 1 for v in y_true])
    pred_attack = np.array([0 if is_benign_label(str(v)) else 1 for v in y_pred])

    precision = float(precision_score(true_attack, pred_attack, zero_division=0))
    recall = float(recall_score(true_attack, pred_attack, zero_division=0))
    f1 = float(f1_score(true_attack, pred_attack, zero_division=0))

    benign_mask = true_attack == 0
    if np.any(benign_mask):
        fpr = float(np.mean(pred_attack[benign_mask] == 1))
    else:
        fpr = 0.0
    return precision, recall, f1, fpr


def train_and_evaluate_baseline_classifiers(
    train_df: pl.DataFrame,
    test_df: pl.DataFrame,
    selected_features: list[str],
    random_seed: int = 42,
) -> list[dict]:
    import pandas as pd

    valid_features = [c for c in selected_features if c in train_df.columns and c in test_df.columns]
    if not valid_features:
        return []

    max_train_rows = 60000
    train_sample = (
        train_df.sample(n=max_train_rows, seed=random_seed)
        if train_df.height > max_train_rows
        else train_df
    )

    train_map, num_cols, cat_cols = _prepare_feature_matrix(train_sample, valid_features)
    test_map, _, _ = _prepare_feature_matrix(test_df, valid_features)

    x_train = pd.DataFrame(train_map)
    x_test = pd.DataFrame(test_map)
    y_train = train_sample["label"].cast(pl.Utf8).to_numpy()
    y_test = test_df["label"].cast(pl.Utf8).to_numpy()

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_cols),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                cat_cols,
            ),
        ],
        remainder="drop",
    )

    models = [
        (
            BaselineModelType.DECISION_TREE,
            DecisionTreeClassifier(max_depth=12, random_state=random_seed),
        ),
        (
            BaselineModelType.RANDOM_FOREST,
            RandomForestClassifier(
                n_estimators=60, max_depth=14, n_jobs=-1, random_state=random_seed
            ),
        ),
    ]

    comparisons: list[dict] = []
    for model_type, estimator in models:
        start = time.perf_counter()
        pipeline = Pipeline(steps=[("prep", preprocessor), ("clf", estimator)])
        pipeline.fit(x_train, y_train)
        y_pred = pipeline.predict(x_test)
        elapsed = round(time.perf_counter() - start, 3)

        accuracy = float(accuracy_score(y_test, y_pred))
        macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
        precision, recall, f1, fpr = _compute_attack_binary_metrics(y_test, y_pred)

        comparisons.append(
            {
                "model_key": model_type.value,
                "accuracy": round(accuracy, 4),
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1_score": round(f1, 4),
                "macro_f1": round(macro_f1, 4),
                "false_positive_rate": round(fpr, 4),
                "coverage": 1.0,
                "training_seconds": elapsed,
            }
        )

    return comparisons
