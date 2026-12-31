from pathlib import Path
import polars as pl
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.enums import ConflictResolutionStrategy, DetectionVerdict, JobStatus
from app.models.entities import UploadJobRecord
from app.repositories.detection_repository import (
    get_upload_job_by_id,
    list_upload_jobs,
    query_detection_flows_by_upload,
)
from app.repositories.mining_repository import get_mining_model_by_id
from app.schemas.detection_schemas import (
    DetectionFlowItem,
    DetectionFlowListResponse,
    SchemaValidationReport,
    TriggeredRuleSummaryItem,
    UploadDetectionSummary,
)
from app.services.csv_detection_service import detect_threats_in_uploaded_csv

router = APIRouter(prefix="/api/detection", tags=["CSV Detection"])


def _serialize_upload_summary(record: UploadJobRecord) -> UploadDetectionSummary:
    return UploadDetectionSummary(
        id=record.id,
        mining_model_id=record.mining_model_id,
        model_name=record.mining_model.name if record.mining_model else f"Model #{record.mining_model_id}",
        original_filename=record.original_filename,
        file_size_bytes=record.file_size_bytes,
        status=JobStatus(record.status),
        has_ground_truth_label=record.has_ground_truth_label,
        conflict_strategy=ConflictResolutionStrategy(record.conflict_strategy),
        validation_report=SchemaValidationReport(**record.validation_report),
        total_flows=record.total_flows,
        suspicious_flows=record.suspicious_flows,
        normal_flows=record.normal_flows,
        uncovered_flows=record.uncovered_flows,
        triggered_rules_summary=[
            TriggeredRuleSummaryItem(**item)
            for item in (record.triggered_rules_summary or [])
        ],
        attack_distribution=dict(record.attack_distribution or {}),
        labeled_metrics=record.labeled_metrics,
        duration_seconds=record.duration_seconds,
        created_at=record.created_at,
    )


@router.post("/upload", response_model=UploadDetectionSummary)
async def upload_csv_for_threat_detection(
    mining_model_id: int = Form(...),
    conflict_strategy: ConflictResolutionStrategy = Form(
        default=ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT
    ),
    enable_ml_fallback: bool = Form(default=False),
    file: UploadFile = File(...),
    session: Session = Depends(get_database_session),
) -> UploadDetectionSummary:
    model = get_mining_model_by_id(session, mining_model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Selected Mining Model not found.")

    file_bytes = await file.read()
    filename = file.filename or "uploaded_flows.csv"
    record = detect_threats_in_uploaded_csv(
        session=session,
        model=model,
        original_filename=filename,
        file_bytes=file_bytes,
        conflict_strategy=conflict_strategy,
        enable_ml_fallback=enable_ml_fallback,
    )
    loaded = get_upload_job_by_id(session, record.id)
    return _serialize_upload_summary(loaded or record)


@router.get("", response_model=list[UploadDetectionSummary])
def get_csv_detection_history(
    session: Session = Depends(get_database_session),
) -> list[UploadDetectionSummary]:
    jobs = list_upload_jobs(session, limit=50)
    return [_serialize_upload_summary(job) for job in jobs]


@router.get("/sample-csv")
def download_real_test_sample_csv(
    model_id: int = Query(...),
    rows: int = Query(default=1500, ge=50, le=10000),
    include_label: bool = Query(default=False),
    session: Session = Depends(get_database_session),
) -> Response:
    model = get_mining_model_by_id(session, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Mining model not found.")
    test_path = Path(model.test_split_path)
    if not test_path.exists():
        raise HTTPException(status_code=404, detail="Held-out test split file not found.")

    test_df = pl.read_parquet(test_path)
    sample_count = min(rows, test_df.height)
    sampled = test_df.sample(n=sample_count, seed=101, shuffle=True)

    keep_cols = [
        c
        for c in ["flow_id", "timestamp", "src_ip", "dst_ip", *model.selected_features]
        if c in sampled.columns
    ]
    if include_label and "label" in sampled.columns:
        keep_cols.append("label")

    unique_cols = list(dict.fromkeys(keep_cols))
    csv_bytes = sampled.select(unique_cols).write_csv().encode("utf-8")
    suffix = "labeled" if include_label else "unlabeled"
    filename = f"ids2018_unseen_test_{suffix}_{sample_count}rows.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{upload_id}", response_model=UploadDetectionSummary)
def get_csv_detection_summary_by_id(
    upload_id: int,
    session: Session = Depends(get_database_session),
) -> UploadDetectionSummary:
    record = get_upload_job_by_id(session, upload_id)
    if not record:
        raise HTTPException(status_code=404, detail="Detection job not found.")
    return _serialize_upload_summary(record)


@router.get("/{upload_id}/flows", response_model=DetectionFlowListResponse)
def get_detected_flows_by_upload_id(
    upload_id: int,
    verdict: DetectionVerdict | None = Query(default=None),
    attack_label: str | None = Query(default=None),
    rule_code: str | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=100),
    session: Session = Depends(get_database_session),
) -> DetectionFlowListResponse:
    job = get_upload_job_by_id(session, upload_id)
    if not job:
        raise HTTPException(status_code=404, detail="Detection job not found.")

    rows, total, available_labels = query_detection_flows_by_upload(
        session=session,
        upload_job_id=upload_id,
        verdict=verdict.value if verdict else None,
        attack_label=attack_label,
        rule_code=rule_code,
        search=search,
        page=page,
        page_size=page_size,
    )
    items = [
        DetectionFlowItem(
            id=r.id,
            row_index=r.row_index,
            flow_identifier=r.flow_identifier,
            src_ip=r.src_ip,
            dst_ip=r.dst_ip,
            protocol=r.protocol,
            verdict=DetectionVerdict(r.verdict),
            predicted_label=r.predicted_label,
            actual_label=r.actual_label,
            matched_rule_code=r.matched_rule_code,
            matched_rule_support=r.matched_rule_support,
            matched_rule_confidence=r.matched_rule_confidence,
            matched_rule_lift=r.matched_rule_lift,
            matched_antecedents=list(r.matched_antecedents or []),
            triggered_rules=list(r.triggered_rules or []),
            discretized_items=list(r.discretized_items or []),
            raw_feature_snapshot=dict(r.raw_feature_snapshot or {}),
        )
        for r in rows
    ]
    return DetectionFlowListResponse(
        upload_job_id=upload_id,
        total=total,
        page=page,
        page_size=page_size,
        available_labels=available_labels,
        flows=items,
    )
