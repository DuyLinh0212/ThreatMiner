from collections import Counter, defaultdict
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.enums import (
    AlgorithmType,
    MiningPreset,
    ReportFormat,
    RuleSortField,
    SortDirection,
)
from app.core.feature_catalog import MINING_PRESET_CONFIGS
from app.models.entities import MiningJobRecord, MiningModelRecord
from app.repositories.dataset_repository import get_dataset_by_id
from app.repositories.mining_repository import (
    delete_mining_model_by_id,
    get_all_rules_for_model,
    get_mining_model_by_id,
    list_mining_jobs,
    list_mining_models,
    query_association_rules_by_model,
)
from app.schemas.mining_schemas import (
    AssociationRuleItem,
    AssociationRuleListResponse,
    AttackGroupComparisonItem,
    AttackGroupComparisonResponse,
    MiningJobResponse,
    MiningModelDetail,
    MiningModelSummary,
    MiningPresetConfig,
    RuleQueryFilters,
    RunMiningRequest,
)
from app.services.fpgrowth_mining_service import execute_mining_pipeline_for_dataset
from app.services.report_export_service import export_model_rules_payload

router = APIRouter(tags=["Mining & Models"])


def _serialize_mining_job(job: MiningJobRecord) -> MiningJobResponse:
    return MiningJobResponse(
        id=job.id,
        dataset_id=job.dataset_id,
        model_name=job.model_name,
        algorithm=AlgorithmType(job.algorithm),
        preset=MiningPreset(job.preset),
        status=job.status,
        train_record_count=job.train_record_count,
        test_record_count=job.test_record_count,
        rule_count=job.rule_count,
        duration_seconds=job.duration_seconds,
        error_message=job.error_message,
        model_id=job.mining_model.id if job.mining_model else None,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


def _serialize_model_summary(model: MiningModelRecord) -> MiningModelSummary:
    return MiningModelSummary(
        id=model.id,
        dataset_id=model.dataset_id,
        mining_job_id=model.mining_job_id,
        name=model.name,
        version=model.version,
        algorithm=AlgorithmType(model.algorithm),
        preset=MiningPreset(model.preset),
        discretization_method=model.discretization_method,
        bin_count=model.bin_count,
        train_ratio=model.train_ratio,
        min_support=model.min_support,
        min_confidence=model.min_confidence,
        min_lift=model.min_lift,
        max_rule_length=model.max_rule_length,
        class_balanced_mining=bool(getattr(model, "class_balanced_mining", False)),
        enable_cba_pruning=bool(getattr(model, "enable_cba_pruning", False)),
        hierarchical_two_stage=bool(getattr(model, "hierarchical_two_stage", False)),
        selected_features=list(model.selected_features),
        rule_count=model.rule_count,
        attack_rule_count=model.attack_rule_count,
        benign_rule_count=model.benign_rule_count,
        avg_confidence=model.avg_confidence,
        max_lift=model.max_lift,
        mining_duration_seconds=model.mining_duration_seconds,
        created_at=model.created_at,
    )


@router.get("/api/mining/presets", response_model=list[MiningPresetConfig])
def get_mining_preset_configurations() -> list[MiningPresetConfig]:
    return [MiningPresetConfig(**cfg) for cfg in MINING_PRESET_CONFIGS.values()]


@router.get("/api/mining/jobs", response_model=list[MiningJobResponse])
def get_mining_job_history(
    session: Session = Depends(get_database_session),
) -> list[MiningJobResponse]:
    jobs = list_mining_jobs(session, limit=50)
    return [_serialize_mining_job(job) for job in jobs]


@router.post("/api/mining/run", response_model=MiningModelSummary)
def run_fpgrowth_mining_job(
    request: RunMiningRequest,
    session: Session = Depends(get_database_session),
) -> MiningModelSummary:
    dataset = get_dataset_by_id(session, request.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    _, model_record = execute_mining_pipeline_for_dataset(session, dataset, request)
    return _serialize_model_summary(model_record)


@router.get("/api/mining/{model_id}/rules", response_model=AssociationRuleListResponse)
def get_association_rules_by_model(
    model_id: int,
    attack_label: str | None = Query(default=None),
    feature: str | None = Query(default=None),
    search: str | None = Query(default=None),
    attack_only: bool = Query(default=False),
    min_support: float | None = Query(default=None, ge=0.0, le=1.0),
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    min_lift: float | None = Query(default=None, ge=0.0),
    min_items: int | None = Query(default=None, ge=2, le=10),
    sort_by: RuleSortField = Query(default=RuleSortField.LIFT),
    sort_order: SortDirection = Query(default=SortDirection.DESC),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=100),
    session: Session = Depends(get_database_session),
) -> AssociationRuleListResponse:
    model = get_mining_model_by_id(session, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")

    filters = RuleQueryFilters(
        attack_label=attack_label,
        feature=feature,
        search=search,
        attack_only=attack_only,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        min_items=min_items,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    rows, total, available_labels, available_features = query_association_rules_by_model(
        session, model_id, filters
    )
    items = [
        AssociationRuleItem(
            id=r.id,
            mining_model_id=r.mining_model_id,
            rule_code=r.rule_code,
            antecedents=list(r.antecedents),
            antecedent_features=list(r.antecedent_features),
            consequent_item=r.consequent_item,
            consequent_label=r.consequent_label,
            is_attack_rule=r.is_attack_rule,
            item_count=r.item_count,
            support=r.support,
            confidence=r.confidence,
            lift=r.lift,
            conviction=r.conviction,
            match_count=r.match_count,
        )
        for r in rows
    ]
    return AssociationRuleListResponse(
        model_id=model_id,
        total=total,
        page=page,
        page_size=page_size,
        available_labels=available_labels,
        available_features=available_features,
        rules=items,
    )


@router.get("/api/mining/{model_id}/compare-attacks", response_model=AttackGroupComparisonResponse)
def compare_rules_across_attack_groups(
    model_id: int,
    session: Session = Depends(get_database_session),
) -> AttackGroupComparisonResponse:
    model = get_mining_model_by_id(session, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")

    rules = get_all_rules_for_model(session, model_id)
    grouped: dict[str, list] = defaultdict(list)
    for rule in rules:
        grouped[rule.consequent_label].append(rule)

    groups: list[AttackGroupComparisonItem] = []
    for label_name, label_rules in grouped.items():
        feat_counter: Counter[str] = Counter()
        for r in label_rules:
            feat_counter.update(r.antecedent_features or [])
        best_rule = max(label_rules, key=lambda r: (r.lift, r.confidence))
        count = len(label_rules)
        groups.append(
            AttackGroupComparisonItem(
                attack_label=label_name,
                rule_count=count,
                avg_support=round(sum(r.support for r in label_rules) / count, 4),
                avg_confidence=round(sum(r.confidence for r in label_rules) / count, 4),
                avg_lift=round(sum(r.lift for r in label_rules) / count, 3),
                max_lift=round(max(r.lift for r in label_rules), 3),
                max_item_count=max(r.item_count for r in label_rules),
                top_features=[feat for feat, _ in feat_counter.most_common(4)],
                top_rule_code=best_rule.rule_code,
            )
        )

    groups.sort(key=lambda g: (g.max_lift, g.rule_count), reverse=True)
    return AttackGroupComparisonResponse(model_id=model_id, groups=groups)


@router.get("/api/mining/{model_id}/export")
def export_mining_model_rules(
    model_id: int,
    format: ReportFormat = Query(default=ReportFormat.CSV),
    session: Session = Depends(get_database_session),
) -> Response:
    try:
        content, media_type, filename = export_model_rules_payload(session, model_id, format)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/models", response_model=list[MiningModelSummary])
def get_saved_mining_models(
    session: Session = Depends(get_database_session),
) -> list[MiningModelSummary]:
    models = list_mining_models(session)
    return [_serialize_model_summary(m) for m in models]


@router.get("/api/models/{model_id}", response_model=MiningModelDetail)
def get_mining_model_detail_by_id(
    model_id: int,
    session: Session = Depends(get_database_session),
) -> MiningModelDetail:
    model = get_mining_model_by_id(session, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")
    summary = _serialize_model_summary(model)
    return MiningModelDetail(
        **summary.model_dump(),
        discretization_thresholds=model.discretization_thresholds,
        item_encoding_map=model.item_encoding_map,
        input_schema=model.input_schema,
    )


@router.delete("/api/models/{model_id}")
def delete_saved_mining_model(
    model_id: int,
    session: Session = Depends(get_database_session),
) -> dict:
    deleted = delete_mining_model_by_id(session, model_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Mining model not found.")
    return {"deleted": True, "model_id": model_id}
