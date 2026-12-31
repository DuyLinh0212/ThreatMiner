from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.repositories.dataset_repository import list_all_datasets
from app.repositories.detection_repository import list_upload_jobs
from app.repositories.evaluation_repository import list_evaluation_records
from app.repositories.mining_repository import list_mining_jobs, list_mining_models
from app.schemas.report_schemas import OverviewResponse

router = APIRouter(prefix="/api/overview", tags=["Overview"])


@router.get("", response_model=OverviewResponse)
def get_dashboard_overview(session: Session = Depends(get_database_session)) -> OverviewResponse:
    datasets = list_all_datasets(session)
    models = list_mining_models(session)
    jobs = list_mining_jobs(session, limit=10)
    evaluations = list_evaluation_records(session)
    uploads = list_upload_jobs(session, limit=10)

    primary_dataset = datasets[0] if datasets else None
    total_records = sum(d.total_records for d in datasets)
    total_features = primary_dataset.total_features if primary_dataset else 0
    total_rules = sum(m.rule_count for m in models)
    total_suspicious = sum(u.suspicious_flows for u in uploads)

    attack_distribution = []
    if primary_dataset:
        attack_distribution = primary_dataset.label_distribution.get("classes", [])

    latest_model = None
    if models:
        m = models[0]
        latest_model = {
            "id": m.id,
            "name": m.name,
            "version": m.version,
            "algorithm": m.algorithm,
            "preset": m.preset,
            "rule_count": m.rule_count,
            "max_lift": m.max_lift,
            "avg_confidence": m.avg_confidence,
            "created_at": m.created_at.isoformat(),
        }

    latest_evaluation = None
    if evaluations:
        ev = evaluations[0]
        latest_evaluation = {
            "id": ev.id,
            "model_name": ev.mining_model.name if ev.mining_model else "",
            "accuracy": ev.accuracy,
            "precision": ev.precision,
            "recall": ev.recall,
            "f1_score": ev.f1_score,
            "macro_f1": ev.macro_f1,
            "coverage": ev.coverage,
            "false_positive_rate": ev.false_positive_rate,
        }

    perf_trend = [
        {
            "evaluation_id": ev.id,
            "model_name": ev.mining_model.name if ev.mining_model else f"Model {ev.mining_model_id}",
            "accuracy": round(ev.accuracy * 100, 2),
            "f1_score": round(ev.f1_score * 100, 2),
            "macro_f1": round(ev.macro_f1 * 100, 2),
            "coverage": round(ev.coverage * 100, 2),
        }
        for ev in reversed(evaluations[:8])
    ]

    recent_jobs = [
        {
            "id": j.id,
            "model_name": j.model_name,
            "algorithm": j.algorithm,
            "preset": j.preset,
            "status": j.status,
            "rule_count": j.rule_count,
            "duration_seconds": j.duration_seconds,
            "started_at": j.started_at.isoformat(),
        }
        for j in jobs[:6]
    ]

    recent_detections = [
        {
            "id": u.id,
            "filename": u.original_filename,
            "status": u.status,
            "total_flows": u.total_flows,
            "suspicious_flows": u.suspicious_flows,
            "normal_flows": u.normal_flows,
            "uncovered_flows": u.uncovered_flows,
            "created_at": u.created_at.isoformat(),
        }
        for u in uploads[:6]
    ]

    return OverviewResponse(
        total_datasets=len(datasets),
        total_records=total_records,
        total_features=total_features,
        total_mining_runs=len(jobs),
        total_models=len(models),
        total_rules=total_rules,
        total_evaluations=len(evaluations),
        total_upload_jobs=len(uploads),
        total_suspicious_flows=total_suspicious,
        latest_model=latest_model,
        latest_evaluation=latest_evaluation,
        attack_distribution=attack_distribution,
        recent_mining_jobs=recent_jobs,
        recent_detections=recent_detections,
        model_performance_trend=perf_trend,
    )
