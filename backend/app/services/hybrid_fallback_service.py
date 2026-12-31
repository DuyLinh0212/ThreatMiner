from pathlib import Path
from types import SimpleNamespace
import joblib
import numpy as np
import pandas as pd
import polars as pl
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.core.enums import DetectionVerdict
from app.core.feature_catalog import is_benign_label
from app.services.baseline_classifier_service import _prepare_feature_matrix


def train_hybrid_fallback_pipeline(
    train_df: pl.DataFrame,
    selected_features: list[str],
    random_seed: int = 42,
    artifact_path: Path | None = None,
) -> Pipeline:
    valid_features = [c for c in selected_features if c in train_df.columns]
    sample_cap = 65000
    if train_df.height > sample_cap:
        sampled_parts: list[pl.DataFrame] = []
        for _, grp in train_df.group_by("label", maintain_order=True):
            cap = min(grp.height, max(500, int(sample_cap * (grp.height / train_df.height))))
            sampled_parts.append(
                grp.sample(n=cap, seed=random_seed, shuffle=True) if grp.height > cap else grp
            )
        train_sample = pl.concat(sampled_parts, how="vertical_relaxed")
    else:
        train_sample = train_df

    train_map, num_cols, cat_cols = _prepare_feature_matrix(train_sample, valid_features)
    x_train = pd.DataFrame(train_map)
    y_train = train_sample["label"].cast(pl.Utf8).to_numpy()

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
    classifier = RandomForestClassifier(
        n_estimators=60,
        max_depth=16,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=random_seed,
    )
    pipeline = Pipeline(steps=[("prep", preprocessor), ("clf", classifier)])
    pipeline.fit(x_train, y_train)

    if artifact_path is not None:
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipeline": pipeline, "features": valid_features}, artifact_path)
    return pipeline


def load_or_train_hybrid_fallback(
    train_split_path: Path,
    selected_features: list[str],
    random_seed: int = 42,
) -> tuple[Pipeline, list[str]]:
    artifact_path = train_split_path.parent / "hybrid_fallback_rf.joblib"
    if artifact_path.exists():
        bundle = joblib.load(artifact_path)
        if bundle.get("features") == selected_features:
            return bundle["pipeline"], bundle["features"]

    train_df = pl.read_parquet(train_split_path)
    pipeline = train_hybrid_fallback_pipeline(
        train_df=train_df,
        selected_features=selected_features,
        random_seed=random_seed,
        artifact_path=artifact_path,
    )
    valid_features = [c for c in selected_features if c in train_df.columns]
    return pipeline, valid_features


def apply_hybrid_ml_fallback_to_uncovered(
    eval_df: pl.DataFrame,
    matches: list[dict],
    triggered_summary: list[dict],
    pipeline: Pipeline,
    valid_features: list[str],
) -> tuple[list[dict], list[dict], int]:
    uncovered_indices = [
        idx for idx, m in enumerate(matches) if m["verdict"] == DetectionVerdict.UNCOVERED
    ]
    if not uncovered_indices:
        return matches, triggered_summary, 0

    subset_df = eval_df[uncovered_indices]
    feat_map, _, _ = _prepare_feature_matrix(subset_df, valid_features)
    x_uncovered = pd.DataFrame(feat_map)

    preds = pipeline.predict(x_uncovered)
    probs = pipeline.predict_proba(x_uncovered)
    max_probs = np.max(probs, axis=1)

    fallback_attack_counts: dict[str, int] = {}
    for pos, row_idx in enumerate(uncovered_indices):
        pred_label = str(preds[pos])
        prob = round(float(max_probs[pos]), 4)
        verdict = (
            DetectionVerdict.NO_ALERT
            if is_benign_label(pred_label)
            else DetectionVerdict.PREDICTED_ATTACK
        )
        fallback_attack_counts[pred_label] = fallback_attack_counts.get(pred_label, 0) + 1
        synthetic_rule = SimpleNamespace(
            rule_code="ML-FALLBACK",
            antecedents=["Hybrid_ML_Fallback_RandomForest"],
            consequent_label=pred_label,
            support=0.0,
            confidence=prob,
            lift=1.0,
        )
        matches[row_idx] = {
            "verdict": verdict,
            "predicted_label": pred_label,
            "winning_rule": synthetic_rule,
            "triggered_rules": [
                {
                    "rule_code": "ML-FALLBACK",
                    "consequent_label": pred_label,
                    "antecedents": ["Hybrid_ML_Fallback_RandomForest"],
                    "support": 0.0,
                    "confidence": prob,
                    "lift": 1.0,
                }
            ],
            "decision_source": "ml_fallback",
        }

    enriched_summary = list(triggered_summary)
    for label_name, count in sorted(
        fallback_attack_counts.items(), key=lambda kv: kv[1], reverse=True
    )[:5]:
        enriched_summary.append(
            {
                "rule_code": "ML-FALLBACK",
                "consequent_label": label_name,
                "antecedents": ["Hybrid_ML_Fallback_RandomForest"],
                "support": 0.0,
                "confidence": 0.90,
                "lift": 1.0,
                "matched_records": int(count),
            }
        )

    return matches, enriched_summary, len(uncovered_indices)
