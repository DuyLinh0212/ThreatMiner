from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.enums import ConflictResolutionStrategy
from app.models.entities import EvaluationRecord, KFoldValidationRecord
from app.repositories.dataset_repository import get_dataset_by_id
from app.repositories.evaluation_repository import (
    get_evaluation_by_id,
    get_kfold_validation_by_id,
    list_evaluation_records,
    list_kfold_validation_records,
)
from app.repositories.mining_repository import get_mining_model_by_id
from app.schemas.evaluation_schemas import (
    BaselineComparisonItem,
    ClassMetricRow,
    EvaluationResponse,
    FoldMetricItem,
    KFoldValidationResponse,
    RunEvaluationRequest,
    RunKFoldRequest,
)
from app.services.evaluation_service import evaluate_mining_model_on_test_split
from app.services.kfold_validation_service import (
    run_stratified_kfold_validation_for_model,
)

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])


def _serialize_evaluation_record(record: EvaluationRecord) -> EvaluationResponse:
    model = record.mining_model
    per_class = [
        ClassMetricRow(**row)
        for row in record.per_class_metrics.get("rows", [])
    ]
    baselines = [
        BaselineComparisonItem(**item)
        for item in record.baseline_comparisons.get("models", [])
    ]
    return EvaluationResponse(
        id=record.id,
        mining_model_id=record.mining_model_id,
        model_name=model.name if model else f"Model #{record.mining_model_id}",
        model_version=model.version if model else "v1.0",
        min_support=model.min_support if model else 0.0,
        min_confidence=model.min_confidence if model else 0.0,
        rule_count=model.rule_count if model else 0,
        mining_duration_seconds=model.mining_duration_seconds if model else 0.0,
        conflict_strategy=ConflictResolutionStrategy(record.conflict_strategy),
        test_record_count=record.test_record_count,
        covered_count=record.covered_count,
        uncovered_count=record.uncovered_count,
        accuracy=record.accuracy,
        precision=record.precision,
        recall=record.recall,
        f1_score=record.f1_score,
        macro_f1=record.macro_f1,
        false_positive_rate=record.false_positive_rate,
        coverage=record.coverage,
        per_class_metrics=per_class,
        confusion_matrix=record.confusion_matrix,
        verdict_breakdown=record.verdict_breakdown,
        top_triggered_rules=list(record.top_triggered_rules or []),
        baseline_comparisons=baselines,
        duration_seconds=record.duration_seconds,
        created_at=record.created_at,
    )


@router.post("/run", response_model=EvaluationResponse)
def run_model_evaluation_on_test(
    request: RunEvaluationRequest,
    session: Session = Depends(get_database_session),
) -> EvaluationResponse:
    model = get_mining_model_by_id(session, request.mining_model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")

    record = evaluate_mining_model_on_test_split(
        session=session,
        model=model,
        conflict_strategy=request.conflict_strategy,
        include_baselines=request.include_baselines,
        enable_ml_fallback=request.enable_ml_fallback,
    )
    loaded = get_evaluation_by_id(session, record.id)
    return _serialize_evaluation_record(loaded or record)


@router.get("", response_model=list[EvaluationResponse])
def get_evaluation_history(
    mining_model_id: int | None = Query(default=None),
    session: Session = Depends(get_database_session),
) -> list[EvaluationResponse]:
    records = list_evaluation_records(session, mining_model_id=mining_model_id)
    return [_serialize_evaluation_record(r) for r in records]


def _serialize_kfold_record(record: KFoldValidationRecord) -> KFoldValidationResponse:
    model = record.mining_model
    return KFoldValidationResponse(
        id=record.id,
        mining_model_id=record.mining_model_id,
        model_name=model.name if model else f"Model #{record.mining_model_id}",
        model_version=model.version if model else "v1.0",
        algorithm=model.algorithm if model else "",
        class_balanced_mining=bool(model.class_balanced_mining) if model else False,
        n_splits=record.n_splits,
        conflict_strategy=ConflictResolutionStrategy(record.conflict_strategy),
        mean_accuracy=record.mean_accuracy,
        std_accuracy=record.std_accuracy,
        mean_precision=record.mean_precision,
        std_precision=record.std_precision,
        mean_recall=record.mean_recall,
        std_recall=record.std_recall,
        mean_f1_score=record.mean_f1_score,
        std_f1_score=record.std_f1_score,
        mean_macro_f1=record.mean_macro_f1,
        std_macro_f1=record.std_macro_f1,
        mean_fpr=record.mean_fpr,
        std_fpr=record.std_fpr,
        mean_coverage=record.mean_coverage,
        std_coverage=record.std_coverage,
        fold_metrics=[FoldMetricItem(**item) for item in (record.fold_metrics or [])],
        duration_seconds=record.duration_seconds,
        created_at=record.created_at,
    )


@router.post("/kfold", response_model=KFoldValidationResponse)
def run_stratified_kfold_validation(
    request: RunKFoldRequest,
    session: Session = Depends(get_database_session),
) -> KFoldValidationResponse:
    if request.n_splits < 3 or request.n_splits > 10:
        raise HTTPException(status_code=400, detail="n_splits must be between 3 and 10.")
    model = get_mining_model_by_id(session, request.mining_model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")
    dataset = get_dataset_by_id(session, model.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    record = run_stratified_kfold_validation_for_model(
        session=session,
        dataset=dataset,
        model=model,
        n_splits=request.n_splits,
        conflict_strategy=request.conflict_strategy,
        enable_ml_fallback=request.enable_ml_fallback,
    )
    loaded = get_kfold_validation_by_id(session, record.id)
    return _serialize_kfold_record(loaded or record)


@router.get("/kfold", response_model=list[KFoldValidationResponse])
def get_kfold_validation_history(
    mining_model_id: int | None = Query(default=None),
    session: Session = Depends(get_database_session),
) -> list[KFoldValidationResponse]:
    records = list_kfold_validation_records(session, mining_model_id=mining_model_id)
    return [_serialize_kfold_record(r) for r in records]


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
def get_evaluation_detail_by_id(
    evaluation_id: int,
    session: Session = Depends(get_database_session),
) -> EvaluationResponse:
    record = get_evaluation_by_id(session, evaluation_id)
    if not record:
        raise HTTPException(status_code=404, detail="Evaluation record not found.")
    return _serialize_evaluation_record(record)
