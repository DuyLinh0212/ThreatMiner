from collections import Counter
from pathlib import Path
import time
import uuid
import numpy as np
import pandas as pd
import polars as pl
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import ConflictResolutionStrategy, DetectionVerdict, JobStatus
from app.core.feature_catalog import IDENTIFIER_COLUMNS, is_benign_label
from app.models.entities import MiningModelRecord, UploadJobRecord
from app.repositories.detection_repository import (
    create_upload_job_record,
    save_detection_results_bulk,
)
from app.repositories.mining_repository import get_all_rules_for_model
from app.services.discretizer_service import transform_dataframe_with_saved_thresholds
from app.services.hybrid_fallback_service import (
    apply_hybrid_ml_fallback_to_uncovered,
    load_or_train_hybrid_fallback,
)
from app.services.rule_matcher_service import match_transactions_batch_against_rules


def validate_uploaded_csv_against_model(
    csv_path: Path,
    original_filename: str,
    model: MiningModelRecord,
) -> tuple[dict, pd.DataFrame | None]:
    file_format_valid = original_filename.lower().endswith(".csv")
    required_features = list(model.selected_features)
    thresholds = model.discretization_thresholds

    if not file_format_valid:
        return (
            {
                "is_valid": False,
                "file_format_valid": False,
                "total_columns": 0,
                "total_rows": 0,
                "required_features": required_features,
                "missing_columns": required_features,
                "type_mismatches": [],
                "unsupported_columns": [],
                "null_cell_count": 0,
                "nan_cell_count": 0,
                "infinite_cell_count": 0,
                "has_label_column": False,
                "errors": ["Only CSV files (.csv) are accepted."],
                "warnings": [],
            },
            None,
        )

    try:
        pdf = pd.read_csv(csv_path, low_memory=False)
    except Exception as exc:
        return (
            {
                "is_valid": False,
                "file_format_valid": False,
                "total_columns": 0,
                "total_rows": 0,
                "required_features": required_features,
                "missing_columns": required_features,
                "type_mismatches": [],
                "unsupported_columns": [],
                "null_cell_count": 0,
                "nan_cell_count": 0,
                "infinite_cell_count": 0,
                "has_label_column": False,
                "errors": [f"Unable to parse CSV file: {exc}"],
                "warnings": [],
            },
            None,
        )

    pdf.columns = [str(c).strip() for c in pdf.columns]
    col_set = set(pdf.columns)
    missing_columns = [feat for feat in required_features if feat not in col_set]

    known_columns = set(required_features) | set(IDENTIFIER_COLUMNS) | {"src_port"}
    unsupported_columns = [col for col in pdf.columns if col not in known_columns]

    type_mismatches: list[dict] = []
    null_cells = 0
    nan_cells = 0
    inf_cells = 0
    errors: list[str] = []
    warnings: list[str] = []

    if pdf.empty:
        errors.append("Uploaded CSV contains zero data rows.")

    if missing_columns:
        errors.append(
            f"Missing {len(missing_columns)} required model feature column(s): {', '.join(missing_columns)}"
        )

    for feat in required_features:
        if feat not in col_set:
            continue
        series = pdf[feat]
        null_cells += int(series.isna().sum())
        cfg = thresholds.get(feat, {})
        if cfg.get("is_numeric"):
            coerced = pd.to_numeric(series, errors="coerce")
            unparseable = int(coerced.isna().sum()) - int(series.isna().sum())
            non_null_total = max(int(series.notna().sum()), 1)
            if unparseable > 0 and (unparseable / non_null_total) > 0.2:
                type_mismatches.append(
                    {
                        "column": feat,
                        "expected_type": "numeric",
                        "observed_type": str(series.dtype),
                        "invalid_rows": unparseable,
                    }
                )
            numeric_vals = coerced.to_numpy(dtype=np.float64, na_value=np.nan)
            nan_cells += int(np.isnan(numeric_vals).sum())
            inf_cells += int(np.isinf(numeric_vals).sum())
            pdf[feat] = coerced

    if type_mismatches:
        mismatched_names = ", ".join(item["column"] for item in type_mismatches)
        errors.append(f"Column data type mismatch detected for: {mismatched_names}")

    if unsupported_columns:
        warnings.append(
            f"{len(unsupported_columns)} extra column(s) outside the model schema will be ignored during rule matching."
        )
    if inf_cells > 0 or null_cells > 0:
        warnings.append(
            f"Detected {null_cells} null and {inf_cells} infinite value(s); cleaned using saved train medians."
        )

    has_label = "label" in col_set and int(pdf["label"].notna().sum()) > 0
    report = {
        "is_valid": len(errors) == 0,
        "file_format_valid": True,
        "total_columns": int(len(pdf.columns)),
        "total_rows": int(len(pdf)),
        "required_features": required_features,
        "missing_columns": missing_columns,
        "type_mismatches": type_mismatches,
        "unsupported_columns": unsupported_columns,
        "null_cell_count": null_cells,
        "nan_cell_count": nan_cells,
        "infinite_cell_count": inf_cells,
        "has_label_column": has_label,
        "errors": errors,
        "warnings": warnings,
    }
    return report, pdf


def _extract_raw_snapshot(row_dict: dict, selected_features: list[str]) -> dict:
    snapshot: dict = {}
    for feat in selected_features:
        val = row_dict.get(feat)
        if isinstance(val, float) and (np.isnan(val) or np.isinf(val)):
            snapshot[feat] = None
        elif isinstance(val, float):
            snapshot[feat] = round(val, 4)
        else:
            snapshot[feat] = val
    return snapshot


def _compute_optional_labeled_metrics(
    actual_labels: list[str], matches: list[dict]
) -> dict:
    predicted = [m["predicted_label"] for m in matches]
    verdicts = [m["verdict"].value for m in matches]
    true_attack = [0 if is_benign_label(lbl) else 1 for lbl in actual_labels]
    pred_attack = [
        1 if v == DetectionVerdict.PREDICTED_ATTACK.value else 0 for v in verdicts
    ]
    return {
        "accuracy": round(float(accuracy_score(actual_labels, predicted)), 4),
        "precision": round(float(precision_score(true_attack, pred_attack, zero_division=0)), 4),
        "recall": round(float(recall_score(true_attack, pred_attack, zero_division=0)), 4),
        "f1_score": round(float(f1_score(true_attack, pred_attack, zero_division=0)), 4),
    }


def _build_detection_rows_and_counts(
    pdf: pd.DataFrame,
    transactions: list[list[str]],
    matches: list[dict],
    actual_labels: list[str | None],
    selected_features: list[str],
) -> tuple[list[dict], int, int, int, Counter[str]]:
    suspicious_count = 0
    normal_count = 0
    uncovered_count = 0
    attack_counter: Counter[str] = Counter()
    results_payload: list[dict] = []

    for idx, (row_dict, items, outcome) in enumerate(
        zip(pdf.to_dict(orient="records"), transactions, matches)
    ):
        verdict: DetectionVerdict = outcome["verdict"]
        winner = outcome["winning_rule"]
        if verdict == DetectionVerdict.PREDICTED_ATTACK:
            suspicious_count += 1
            attack_counter[outcome["predicted_label"]] += 1
        elif verdict == DetectionVerdict.NO_ALERT:
            normal_count += 1
        else:
            uncovered_count += 1

        flow_id_raw = row_dict.get("flow_id")
        flow_identifier = (
            str(flow_id_raw)[:190]
            if flow_id_raw is not None and pd.notna(flow_id_raw)
            else f"FLOW-{idx + 1:06d}"
        )
        results_payload.append(
            {
                "row_index": idx + 1,
                "flow_identifier": flow_identifier,
                "src_ip": str(row_dict["src_ip"]) if "src_ip" in row_dict and pd.notna(row_dict["src_ip"]) else None,
                "dst_ip": str(row_dict["dst_ip"]) if "dst_ip" in row_dict and pd.notna(row_dict["dst_ip"]) else None,
                "protocol": str(row_dict["protocol"]) if "protocol" in row_dict and pd.notna(row_dict["protocol"]) else None,
                "verdict": verdict.value,
                "predicted_label": outcome["predicted_label"],
                "actual_label": actual_labels[idx],
                "matched_rule_code": winner.rule_code if winner else None,
                "matched_rule_support": winner.support if winner else None,
                "matched_rule_confidence": winner.confidence if winner else None,
                "matched_rule_lift": winner.lift if winner else None,
                "matched_antecedents": winner.antecedents if winner else [],
                "triggered_rules": outcome["triggered_rules"],
                "discretized_items": items,
                "raw_feature_snapshot": _extract_raw_snapshot(row_dict, selected_features),
            }
        )

    return results_payload, suspicious_count, normal_count, uncovered_count, attack_counter


def detect_threats_in_uploaded_csv(
    session: Session,
    model: MiningModelRecord,
    original_filename: str,
    file_bytes: bytes,
    conflict_strategy: ConflictResolutionStrategy,
    enable_ml_fallback: bool = False,
) -> UploadJobRecord:
    settings.ensure_storage_directories()
    started = time.perf_counter()

    uploads_dir = settings.resolve_storage_path(settings.data_uploads_dir)
    stored_path = uploads_dir / f"{uuid.uuid4().hex}_{Path(original_filename).name}"
    stored_path.write_bytes(file_bytes)

    validation_report, pdf = validate_uploaded_csv_against_model(
        csv_path=stored_path,
        original_filename=original_filename,
        model=model,
    )
    if not validation_report["is_valid"] or pdf is None:
        return create_upload_job_record(
            session,
            {
                "mining_model_id": model.id,
                "original_filename": original_filename,
                "stored_path": str(stored_path),
                "file_size_bytes": len(file_bytes),
                "status": JobStatus.FAILED.value,
                "has_ground_truth_label": False,
                "conflict_strategy": conflict_strategy.value,
                "validation_report": validation_report,
                "duration_seconds": round(time.perf_counter() - started, 3),
            },
        )

    pl_df = pl.from_pandas(pdf)
    transactions = transform_dataframe_with_saved_thresholds(
        df=pl_df,
        thresholds=model.discretization_thresholds,
        include_label=False,
    )
    matches, triggered_summary = match_transactions_batch_against_rules(
        transactions=transactions,
        rules=get_all_rules_for_model(session, model.id),
        strategy=conflict_strategy,
    )
    train_path = Path(model.train_split_path)
    if enable_ml_fallback and train_path.exists():
        fallback_pipe, fallback_feats = load_or_train_hybrid_fallback(
            train_split_path=train_path,
            selected_features=list(model.selected_features),
            random_seed=model.random_seed,
        )
        matches, triggered_summary, ml_fb_count = apply_hybrid_ml_fallback_to_uncovered(
            eval_df=pl_df,
            matches=matches,
            triggered_summary=triggered_summary,
            pipeline=fallback_pipe,
            valid_features=fallback_feats,
        )
        if ml_fb_count > 0:
            validation_report["warnings"].append(
                f"Hybrid SOC ML Fallback (Random Forest) classified {ml_fb_count} uncovered flow(s) without an exact association rule match."
            )
    has_label = bool(validation_report["has_label_column"])
    actual_labels: list[str | None] = (
        [str(v) if pd.notna(v) else None for v in pdf["label"].tolist()]
        if has_label
        else [None] * len(pdf)
    )
    results_payload, suspicious_count, normal_count, uncovered_count, attack_counter = (
        _build_detection_rows_and_counts(
            pdf, transactions, matches, actual_labels, list(model.selected_features)
        )
    )
    labeled_metrics = (
        _compute_optional_labeled_metrics([str(lbl) for lbl in actual_labels], matches)
        if has_label and all(lbl is not None for lbl in actual_labels)
        else None
    )
    upload_job = create_upload_job_record(
        session,
        {
            "mining_model_id": model.id,
            "original_filename": original_filename,
            "stored_path": str(stored_path),
            "file_size_bytes": len(file_bytes),
            "status": JobStatus.COMPLETED.value,
            "has_ground_truth_label": has_label,
            "conflict_strategy": conflict_strategy.value,
            "validation_report": validation_report,
            "total_flows": len(matches),
            "suspicious_flows": suspicious_count,
            "normal_flows": normal_count,
            "uncovered_flows": uncovered_count,
            "triggered_rules_summary": triggered_summary,
            "attack_distribution": dict(attack_counter.most_common()),
            "labeled_metrics": labeled_metrics,
            "duration_seconds": round(time.perf_counter() - started, 3),
        },
    )
    save_detection_results_bulk(session, upload_job.id, results_payload)
    return upload_job
