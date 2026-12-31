from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import DatasetRecord


def list_all_datasets(session: Session) -> list[DatasetRecord]:
    stmt = select(DatasetRecord).order_by(DatasetRecord.created_at.desc())
    return list(session.scalars(stmt).all())


def get_dataset_by_id(session: Session, dataset_id: int) -> DatasetRecord | None:
    return session.get(DatasetRecord, dataset_id)


def get_dataset_by_slug(session: Session, slug: str) -> DatasetRecord | None:
    stmt = select(DatasetRecord).where(DatasetRecord.slug == slug)
    return session.scalars(stmt).first()


def upsert_dataset_record(session: Session, payload: dict) -> DatasetRecord:
    existing = get_dataset_by_slug(session, payload["slug"])
    if existing:
        for key, value in payload.items():
            setattr(existing, key, value)
        session.commit()
        session.refresh(existing)
        return existing

    record = DatasetRecord(**payload)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record
