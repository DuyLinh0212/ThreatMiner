from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.enums import ReportEntityType, ReportFormat
from app.repositories.detection_repository import list_upload_jobs
from app.repositories.evaluation_repository import list_evaluation_records
from app.repositories.mining_repository import list_mining_models
from app.schemas.report_schemas import ReportHistoryItem, ReportListResponse
from app.services.report_export_service import export_report_by_composite_id

router = APIRouter(prefix="/api/reports", tags=["Reports"])


ALGORITHM_LABELS = {
    "spark_fpgrowth": "Spark MLlib FP-Growth",
    "mlxtend_fpgrowth": "MLxtend FP-Growth",
    "mlxtend_apriori": "MLxtend Apriori",
}

DISCRETIZATION_LABELS = {
    "quantile": "Quantile",
    "equal_width": "Equal Width",
    "supervised_tree": "Supervised Tree",
}

STRATEGY_LABELS = {
    "confidence_lift_support": "Confidence → Lift → Support",
    "lift_confidence_support": "Lift → Confidence → Support",
    "support_confidence_lift": "Support → Confidence → Lift",
    "cmar_weighted_voting": "CMAR Weighted Voting",
}


@router.get("", response_model=ReportListResponse)
def get_analysis_report_history(
    entity_type: ReportEntityType | None = Query(default=None),
    search: str | None = Query(default=None),
    session: Session = Depends(get_database_session),
) -> ReportListResponse:
    items: list[ReportHistoryItem] = []

    if entity_type in (None, ReportEntityType.MINING_MODEL):
        for model in list_mining_models(session):
            algo_name = ALGORITHM_LABELS.get(model.algorithm, model.algorithm)
            disc_name = DISCRETIZATION_LABELS.get(model.discretization_method, model.discretization_method)
            items.append(
                ReportHistoryItem(
                    report_id=f"mining_model-{model.id}",
                    entity_type=ReportEntityType.MINING_MODEL,
                    entity_id=model.id,
                    title=f"{model.name} ({model.version})",
                    subtitle=f"{algo_name} · {disc_name} ({model.bin_count} bins)",
                    status="completed",
                    primary_metric_label="rules",
                    primary_metric_value=str(model.rule_count),
                    secondary_metric_label="max_lift",
                    secondary_metric_value=f"{model.max_lift:.2f}x",
                    created_at=model.created_at,
                )
            )

    if entity_type in (None, ReportEntityType.EVALUATION):
        for ev in list_evaluation_records(session):
            model_name = ev.mining_model.name if ev.mining_model else f"Model #{ev.mining_model_id}"
            strat_label = STRATEGY_LABELS.get(ev.conflict_strategy, ev.conflict_strategy)
            items.append(
                ReportHistoryItem(
                    report_id=f"evaluation-{ev.id}",
                    entity_type=ReportEntityType.EVALUATION,
                    entity_id=ev.id,
                    title=f"{model_name} — Test Evaluation #{ev.id}",
                    subtitle=f"{ev.test_record_count:,} flows · {strat_label}",
                    status="completed",
                    primary_metric_label="f1_score",
                    primary_metric_value=f"{ev.f1_score * 100:.1f}%",
                    secondary_metric_label="coverage",
                    secondary_metric_value=f"{ev.coverage * 100:.1f}%",
                    created_at=ev.created_at,
                )
            )

    if entity_type in (None, ReportEntityType.DETECTION):
        for job in list_upload_jobs(session, limit=50):
            items.append(
                ReportHistoryItem(
                    report_id=f"detection-{job.id}",
                    entity_type=ReportEntityType.DETECTION,
                    entity_id=job.id,
                    title=job.original_filename,
                    subtitle=f"{job.total_flows:,} flows · {job.mining_model.name if job.mining_model else ''}",
                    status=job.status,
                    primary_metric_label="suspicious",
                    primary_metric_value=f"{job.suspicious_flows:,}",
                    secondary_metric_label="uncovered",
                    secondary_metric_value=f"{job.uncovered_flows:,}",
                    created_at=job.created_at,
                )
            )

    if search:
        term = search.strip().lower()
        items = [
            it
            for it in items
            if term in it.title.lower() or term in it.subtitle.lower() or term in it.report_id.lower()
        ]

    items.sort(key=lambda it: it.created_at, reverse=True)
    return ReportListResponse(total=len(items), items=items)


@router.get("/{report_id}/export")
def export_analysis_report_by_id(
    report_id: str,
    format: ReportFormat = Query(default=ReportFormat.PDF),
    session: Session = Depends(get_database_session),
) -> Response:
    try:
        content, media_type, filename = export_report_by_composite_id(
            session=session, report_id=report_id, fmt=format
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
