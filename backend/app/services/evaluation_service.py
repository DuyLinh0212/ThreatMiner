from collections import Counter
from pathlib import Path
import time
import numpy as np
import polars as pl
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sqlalchemy.orm import Session

from app.core.enums import ConflictResolutionStrategy, DetectionVerdict
from app.core.feature_catalog import is_benign_label
from app.models.entities import EvaluationRecord, MiningModelRecord
from app.repositories.evaluation_repository import save_evaluation_record
from app.repositories.mining_repository import get_all_rules_for_model
from app.services.baseline_classifier_service import (
    train_and_evaluate_baseline_classifiers,
)
from app.services.discretizer_service import transform_dataframe_with_saved_thresholds
from app.services.hybrid_fallback_service import (
    apply_hybrid_ml_fallback_to_uncovered,
    load_or_train_hybrid_fallback,
)
from app.services.rule_matcher_service import match_transactions_batch_against_rules


def _compute_per_class_metrics(
    actual_labels: list[str],
    predicted_labels: list[str],
    unique_classes: list[str],
) -> tuple[list[dict], float]:
    rows: list[dict] = []
    f1_values: list[float] = []

    for cls in unique_classes:
        y_true_bin = [1 if val == cls else 0 for val in actual_labels]
        y_pred_bin = [1 if val == cls else 0 for val in predicted_labels]
        support_cnt = sum(y_true_bin)
        prec = float(precision_score(y_true_bin, y_pred_bin, zero_division=0))
        rec = float(recall_score(y_true_bin, y_pred_bin, zero_division=0))
        f1 = float(f1_score(y_true_bin, y_pred_bin, zero_division=0))
        f1_values.append(f1)
        rows.append(
            {
                "label": cls,
                "support_count": int(support_cnt),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
            }
        )

    macro_f1 = round(float(np.mean(f1_values)), 4) if f1_values else 0.0
    return rows, macro_f1


def _build_confusion_matrix_payload(
    actual_labels: list[str],
    predicted_labels: list[str],
    actual_classes: list[str],
) -> dict:
    pred_columns = list(actual_classes)
    if "Uncovered" in predicted_labels and "Uncovered" not in pred_columns:
        pred_columns.append("Uncovered")

    row_index = {lbl: i for i, lbl in enumerate(actual_classes)}
    col_index = {lbl: i for i, lbl in enumerate(pred_columns)}
    matrix = [[0 for _ in pred_columns] for _ in actual_classes]

    for actual, pred in zip(actual_labels, predicted_labels):
        r_idx = row_index.get(actual)
        c_idx = col_index.get(pred)
        if r_idx is not None and c_idx is not None:
            matrix[r_idx][c_idx] += 1

    return {
        "actual_labels": actual_classes,
        "predicted_labels": pred_columns,
        "matrix": matrix,
    }


def _compute_rule_hit_accuracy(
    actual_labels: list[str],
    matches: list[dict],
    triggered_summary: list[dict],
) -> list[dict]:
    correct_by_rule: Counter[str] = Counter()
    total_by_rule: Counter[str] = Counter()

    for actual, outcome in zip(actual_labels, matches):
        winner = outcome["winning_rule"]
        if winner is None:
            continue
        total_by_rule[winner.rule_code] += 1
        if winner.consequent_label == actual:
            correct_by_rule[winner.rule_code] += 1

    enriched: list[dict] = []
    for item in triggered_summary:
        code = item["rule_code"]
        hits = total_by_rule.get(code, 0)
        correct = correct_by_rule.get(code, 0)
        enriched.append(
            {
                **item,
                "test_hit_count": int(hits),
                "test_correct_count": int(correct),
                "test_precision": round(correct / max(hits, 1), 4),
            }
        )
    return enriched


def evaluate_mining_model_on_test_split(
    session: Session,
    model: MiningModelRecord,
    conflict_strategy: ConflictResolutionStrategy,
    include_baselines: bool = True,
    enable_ml_fallback: bool = False,
) -> EvaluationRecord:
    started = time.perf_counter()
    test_path = Path(model.test_split_path)
    if not test_path.exists():
        raise FileNotFoundError(f"Test split parquet missing for model {model.id}: {test_path}")

    test_df = pl.read_parquet(test_path)
    rules = get_all_rules_for_model(session, model.id)

    test_transactions = transform_dataframe_with_saved_thresholds(
        df=test_df,
        thresholds=model.discretization_thresholds,
        include_label=False,
    )
    matches, triggered_summary = match_transactions_batch_against_rules(
        transactions=test_transactions,
        rules=rules,
        strategy=conflict_strategy,
    )

    ml_fallback_count = 0
    rule_covered_count = sum(
        1 for m in matches if m["verdict"] != DetectionVerdict.UNCOVERED
    )
    train_path = Path(model.train_split_path)
    if enable_ml_fallback and train_path.exists():
        fallback_pipe, fallback_feats = load_or_train_hybrid_fallback(
            train_split_path=train_path,
            selected_features=list(model.selected_features),
            random_seed=model.random_seed,
        )
        matches, triggered_summary, ml_fallback_count = apply_hybrid_ml_fallback_to_uncovered(
            eval_df=test_df,
            matches=matches,
            triggered_summary=triggered_summary,
            pipeline=fallback_pipe,
            valid_features=fallback_feats,
        )

    actual_labels = test_df["label"].cast(pl.Utf8).fill_null("Unknown").to_list()
    predicted_labels = [m["predicted_label"] for m in matches]
    verdicts = [m["verdict"].value for m in matches]

    total_test = len(actual_labels)
    uncovered_count = sum(1 for v in verdicts if v == DetectionVerdict.UNCOVERED.value)
    covered_count = total_test - uncovered_count
    coverage = round(covered_count / max(total_test, 1), 4)

    accuracy = round(float(accuracy_score(actual_labels, predicted_labels)), 4)

    true_is_attack = [0 if is_benign_label(lbl) else 1 for lbl in actual_labels]
    pred_is_attack = [
        1 if v == DetectionVerdict.PREDICTED_ATTACK.value else 0 for v in verdicts
    ]

    precision = round(float(precision_score(true_is_attack, pred_is_attack, zero_division=0)), 4)
    recall = round(float(recall_score(true_is_attack, pred_is_attack, zero_division=0)), 4)
    f1 = round(float(f1_score(true_is_attack, pred_is_attack, zero_division=0)), 4)

    benign_total = sum(1 for flag in true_is_attack if flag == 0)
    false_positives = sum(
        1 for t_flag, p_flag in zip(true_is_attack, pred_is_attack) if t_flag == 0 and p_flag == 1
    )
    fpr = round(false_positives / max(benign_total, 1), 4)

    class_counts = Counter(actual_labels)
    ordered_classes = [lbl for lbl, _ in class_counts.most_common()]
    per_class_rows, macro_f1 = _compute_per_class_metrics(
        actual_labels, predicted_labels, ordered_classes
    )
    confusion = _build_confusion_matrix_payload(
        actual_labels, predicted_labels, ordered_classes
    )
    enriched_rules = _compute_rule_hit_accuracy(actual_labels, matches, triggered_summary)

    verdict_counts = Counter(verdicts)
    verdict_breakdown = {
        DetectionVerdict.PREDICTED_ATTACK.value: int(
            verdict_counts.get(DetectionVerdict.PREDICTED_ATTACK.value, 0)
        ),
        DetectionVerdict.NO_ALERT.value: int(
            verdict_counts.get(DetectionVerdict.NO_ALERT.value, 0)
        ),
        DetectionVerdict.UNCOVERED.value: int(
            verdict_counts.get(DetectionVerdict.UNCOVERED.value, 0)
        ),
        "rule_covered": int(rule_covered_count),
        "ml_fallback": int(ml_fallback_count),
        "hybrid_enabled": bool(enable_ml_fallback),
    }

    baselines: list[dict] = []
    if include_baselines and train_path.exists():
        train_df = pl.read_parquet(train_path)
        baselines = train_and_evaluate_baseline_classifiers(
            train_df=train_df,
            test_df=test_df,
            selected_features=list(model.selected_features),
            random_seed=model.random_seed,
        )

    elapsed = round(time.perf_counter() - started, 3)
    return save_evaluation_record(
        session,
        {
            "mining_model_id": model.id,
            "conflict_strategy": conflict_strategy.value,
            "test_record_count": total_test,
            "covered_count": covered_count,
            "uncovered_count": uncovered_count,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "macro_f1": macro_f1,
            "false_positive_rate": fpr,
            "coverage": coverage,
            "per_class_metrics": {"rows": per_class_rows},
            "confusion_matrix": confusion,
            "verdict_breakdown": verdict_breakdown,
            "top_triggered_rules": enriched_rules,
            "baseline_comparisons": {"models": baselines},
            "duration_seconds": elapsed,
        },
    )
