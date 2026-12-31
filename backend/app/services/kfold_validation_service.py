from pathlib import Path
from types import SimpleNamespace
import time
import numpy as np
import polars as pl
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold
from sqlalchemy.orm import Session

from app.core.enums import AlgorithmType, ConflictResolutionStrategy, DetectionVerdict, DiscretizationMethod
from app.core.feature_catalog import is_benign_label
from app.models.entities import DatasetRecord, KFoldValidationRecord, MiningModelRecord
from app.repositories.evaluation_repository import save_kfold_validation_record
from app.services.discretizer_service import (
    fit_discretization_thresholds_on_train,
    transform_dataframe_with_saved_thresholds,
)
from app.services.fpgrowth_mining_service import mine_rules_with_algorithm
from app.services.hybrid_fallback_service import (
    apply_hybrid_ml_fallback_to_uncovered,
    train_hybrid_fallback_pipeline,
)
from app.services.rule_matcher_service import match_transactions_batch_against_rules


def _compute_fold_evaluation_metrics(
    actual_labels: list[str],
    matches: list[dict],
) -> dict:
    predicted_labels = [m["predicted_label"] for m in matches]
    verdicts = [m["verdict"].value for m in matches]
    total = max(len(actual_labels), 1)
    uncovered = sum(1 for v in verdicts if v == DetectionVerdict.UNCOVERED.value)
    coverage = (total - uncovered) / total

    accuracy = float(accuracy_score(actual_labels, predicted_labels))
    true_attack = [0 if is_benign_label(lbl) else 1 for lbl in actual_labels]
    pred_attack = [1 if v == DetectionVerdict.PREDICTED_ATTACK.value else 0 for v in verdicts]

    precision = float(precision_score(true_attack, pred_attack, zero_division=0))
    recall = float(recall_score(true_attack, pred_attack, zero_division=0))
    f1 = float(f1_score(true_attack, pred_attack, zero_division=0))

    unique_actual = sorted(set(actual_labels))
    class_f1s = [
        float(
            f1_score(
                [1 if val == cls else 0 for val in actual_labels],
                [1 if val == cls else 0 for val in predicted_labels],
                zero_division=0,
            )
        )
        for cls in unique_actual
    ]
    macro_f1 = float(np.mean(class_f1s)) if class_f1s else 0.0

    benign_total = sum(1 for flag in true_attack if flag == 0)
    false_positives = sum(
        1 for t_flag, p_flag in zip(true_attack, pred_attack) if t_flag == 0 and p_flag == 1
    )
    fpr = false_positives / max(benign_total, 1)

    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "macro_f1": round(macro_f1, 4),
        "false_positive_rate": round(fpr, 4),
        "coverage": round(coverage, 4),
    }


def _build_stratified_fold_indices(
    labels: np.ndarray, n_splits: int, random_seed: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    counts = {}
    for lbl in labels:
        counts[lbl] = counts.get(lbl, 0) + 1

    valid_mask = np.array([counts[lbl] >= n_splits for lbl in labels], dtype=bool)
    valid_indices = np.where(valid_mask)[0]
    tiny_indices = np.where(~valid_mask)[0]

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_seed)
    folds: list[tuple[np.ndarray, np.ndarray]] = []
    for tr_rel, va_rel in skf.split(valid_indices, labels[valid_indices]):
        tr_idx = np.concatenate([valid_indices[tr_rel], tiny_indices])
        va_idx = valid_indices[va_rel]
        folds.append((tr_idx, va_idx))
    return folds


def run_stratified_kfold_validation_for_model(
    session: Session,
    dataset: DatasetRecord,
    model: MiningModelRecord,
    n_splits: int,
    conflict_strategy: ConflictResolutionStrategy,
    enable_ml_fallback: bool = False,
) -> KFoldValidationRecord:
    overall_start = time.perf_counter()
    full_df = pl.read_parquet(Path(dataset.parquet_path)).filter(
        pl.col(dataset.label_column).is_not_null()
    )
    labels_arr = full_df[dataset.label_column].cast(pl.Utf8).to_numpy()
    folds = _build_stratified_fold_indices(labels_arr, n_splits, model.random_seed)

    selected_features = list(model.selected_features)
    method = DiscretizationMethod(model.discretization_method)
    algorithm = AlgorithmType(model.algorithm)
    fold_algo = (
        AlgorithmType.MLXTEND_FPGROWTH
        if algorithm == AlgorithmType.SPARK_FPGROWTH
        else algorithm
    )

    fold_metrics: list[dict] = []
    for fold_num, (train_idx, val_idx) in enumerate(folds, start=1):
        fold_start = time.perf_counter()
        fold_train = full_df[train_idx.tolist()]
        fold_val = full_df[val_idx.tolist()]

        thresholds, item_encoding_map = fit_discretization_thresholds_on_train(
            train_df=fold_train,
            selected_features=selected_features,
            method=method,
            bin_count=model.bin_count,
            label_column=dataset.label_column,
            random_seed=model.random_seed + fold_num,
        )
        train_txs = transform_dataframe_with_saved_thresholds(
            df=fold_train,
            thresholds=thresholds,
            include_label=True,
            label_column=dataset.label_column,
        )
        rules_dicts = mine_rules_with_algorithm(
            algorithm=fold_algo,
            transactions=train_txs,
            item_encoding_map=item_encoding_map,
            min_support=model.min_support,
            min_confidence=model.min_confidence,
            min_lift=model.min_lift,
            max_rule_length=model.max_rule_length,
            include_benign_rules=(model.benign_rule_count > 0),
            class_balanced_mining=bool(model.class_balanced_mining),
            enable_cba_pruning=bool(getattr(model, "enable_cba_pruning", False)),
            hierarchical_two_stage=bool(getattr(model, "hierarchical_two_stage", False)),
        )
        rule_objs = [SimpleNamespace(**r) for r in rules_dicts]

        val_txs = transform_dataframe_with_saved_thresholds(
            df=fold_val,
            thresholds=thresholds,
            include_label=False,
        )
        matches, trig_summary = match_transactions_batch_against_rules(
            transactions=val_txs,
            rules=rule_objs,  # type: ignore[arg-type]
            strategy=conflict_strategy,
        )
        if enable_ml_fallback:
            valid_feats = [c for c in selected_features if c in fold_train.columns]
            fb_pipe = train_hybrid_fallback_pipeline(
                train_df=fold_train,
                selected_features=valid_feats,
                random_seed=model.random_seed + fold_num,
            )
            matches, _, _ = apply_hybrid_ml_fallback_to_uncovered(
                eval_df=fold_val,
                matches=matches,
                triggered_summary=trig_summary,
                pipeline=fb_pipe,
                valid_features=valid_feats,
            )
        actual_val_labels = fold_val[dataset.label_column].cast(pl.Utf8).to_list()
        metrics = _compute_fold_evaluation_metrics(actual_val_labels, matches)

        fold_metrics.append(
            {
                "fold": fold_num,
                "train_size": int(fold_train.height),
                "val_size": int(fold_val.height),
                "rule_count": len(rules_dicts),
                **metrics,
                "duration_seconds": round(time.perf_counter() - fold_start, 3),
            }
        )

    def _agg(field: str) -> tuple[float, float]:
        vals = [float(f[field]) for f in fold_metrics]
        return round(float(np.mean(vals)), 4), round(float(np.std(vals)), 4)

    m_acc, s_acc = _agg("accuracy")
    m_prec, s_prec = _agg("precision")
    m_rec, s_rec = _agg("recall")
    m_f1, s_f1 = _agg("f1_score")
    m_mf1, s_mf1 = _agg("macro_f1")
    m_fpr, s_fpr = _agg("false_positive_rate")
    m_cov, s_cov = _agg("coverage")

    return save_kfold_validation_record(
        session,
        {
            "mining_model_id": model.id,
            "n_splits": n_splits,
            "conflict_strategy": conflict_strategy.value,
            "mean_accuracy": m_acc,
            "std_accuracy": s_acc,
            "mean_precision": m_prec,
            "std_precision": s_prec,
            "mean_recall": m_rec,
            "std_recall": s_rec,
            "mean_f1_score": m_f1,
            "std_f1_score": s_f1,
            "mean_macro_f1": m_mf1,
            "std_macro_f1": s_mf1,
            "mean_fpr": m_fpr,
            "std_fpr": s_fpr,
            "mean_coverage": m_cov,
            "std_coverage": s_cov,
            "fold_metrics": fold_metrics,
            "duration_seconds": round(time.perf_counter() - overall_start, 3),
        },
    )
