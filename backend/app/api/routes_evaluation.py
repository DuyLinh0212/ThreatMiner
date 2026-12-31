from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.enums import ConflictResolutionStrategy
from app.models.entities import EvaluationRecord
from app.repositories.evaluation_repository import (
    get_evaluation_by_id,
    list_evaluation_records,
)
from app.repositories.mining_repository import get_mining_model_by_id
from app.schemas.evaluation_schemas import (
    BaselineComparisonItem,
    ClassMetricRow,
    EvaluationResponse,
    RunEvaluationRequest,
)
from app.services.evaluation_service import evaluate_mining_model_on_test_split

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


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
def get_evaluation_detail_by_id(
    evaluation_id: int,
    session: Session = Depends(get_database_session),
) -> EvaluationResponse:
    record = get_evaluation_by_id(session, evaluation_id)
    if not record:
        raise HTTPException(status_code=404, detail="Evaluation record not found.")
    return _serialize_evaluation_record(record)
