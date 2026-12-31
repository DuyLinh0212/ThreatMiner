from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import DetectionResultRecord, UploadJobRecord


def create_upload_job_record(session: Session, payload: dict) -> UploadJobRecord:
    record = UploadJobRecord(**payload)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def save_detection_results_bulk(
    session: Session, upload_job_id: int, results_payload: list[dict]
) -> None:
    objects = [
        DetectionResultRecord(upload_job_id=upload_job_id, **item)
        for item in results_payload
    ]
    if objects:
        session.bulk_save_objects(objects)
        session.commit()


def list_upload_jobs(session: Session, limit: int = 50) -> list[UploadJobRecord]:
    stmt = (
        select(UploadJobRecord)
        .options(joinedload(UploadJobRecord.mining_model))
        .order_by(UploadJobRecord.created_at.desc())
        .limit(limit)
    )
    return list(session.scalars(stmt).all())


def get_upload_job_by_id(session: Session, upload_job_id: int) -> UploadJobRecord | None:
    stmt = (
        select(UploadJobRecord)
        .options(joinedload(UploadJobRecord.mining_model))
        .where(UploadJobRecord.id == upload_job_id)
    )
    return session.scalars(stmt).first()


def query_detection_flows_by_upload(
    session: Session,
    upload_job_id: int,
    verdict: str | None = None,
    attack_label: str | None = None,
    rule_code: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[DetectionResultRecord], int, list[str]]:
    stmt = select(DetectionResultRecord).where(
        DetectionResultRecord.upload_job_id == upload_job_id
    )
    if verdict:
        stmt = stmt.where(DetectionResultRecord.verdict == verdict)
    if attack_label:
        stmt = stmt.where(DetectionResultRecord.predicted_label == attack_label)
    if rule_code:
        stmt = stmt.where(DetectionResultRecord.matched_rule_code == rule_code)
    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                DetectionResultRecord.flow_identifier.ilike(term),
                DetectionResultRecord.src_ip.ilike(term),
                DetectionResultRecord.dst_ip.ilike(term),
                DetectionResultRecord.predicted_label.ilike(term),
                DetectionResultRecord.matched_rule_code.ilike(term),
                cast(DetectionResultRecord.matched_antecedents, String).ilike(term),
            )
        )

    total = int(session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    offset = (page - 1) * page_size
    rows = list(
        session.scalars(
            stmt.order_by(DetectionResultRecord.row_index.asc())
            .offset(offset)
            .limit(page_size)
        ).all()
    )

    labels_stmt = (
        select(DetectionResultRecord.predicted_label)
        .where(DetectionResultRecord.upload_job_id == upload_job_id)
        .distinct()
        .order_by(DetectionResultRecord.predicted_label)
    )
    available_labels = list(session.scalars(labels_stmt).all())
    return rows, total, available_labels
