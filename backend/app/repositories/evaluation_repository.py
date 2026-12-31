from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import EvaluationRecord, KFoldValidationRecord


def save_evaluation_record(session: Session, payload: dict) -> EvaluationRecord:
    record = EvaluationRecord(**payload)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def list_evaluation_records(
    session: Session, mining_model_id: int | None = None
) -> list[EvaluationRecord]:
    stmt = (
        select(EvaluationRecord)
        .options(joinedload(EvaluationRecord.mining_model))
        .order_by(EvaluationRecord.created_at.desc())
    )
    if mining_model_id is not None:
        stmt = stmt.where(EvaluationRecord.mining_model_id == mining_model_id)
    return list(session.scalars(stmt).all())


def get_evaluation_by_id(session: Session, evaluation_id: int) -> EvaluationRecord | None:
    stmt = (
        select(EvaluationRecord)
        .options(joinedload(EvaluationRecord.mining_model))
        .where(EvaluationRecord.id == evaluation_id)
    )
    return session.scalars(stmt).first()


def save_kfold_validation_record(
    session: Session, payload: dict
) -> KFoldValidationRecord:
    record = KFoldValidationRecord(**payload)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def list_kfold_validation_records(
    session: Session, mining_model_id: int | None = None
) -> list[KFoldValidationRecord]:
    stmt = (
        select(KFoldValidationRecord)
        .options(joinedload(KFoldValidationRecord.mining_model))
        .order_by(KFoldValidationRecord.created_at.desc())
    )
    if mining_model_id is not None:
        stmt = stmt.where(KFoldValidationRecord.mining_model_id == mining_model_id)
    return list(session.scalars(stmt).all())


def get_kfold_validation_by_id(
    session: Session, kfold_id: int
) -> KFoldValidationRecord | None:
    stmt = (
        select(KFoldValidationRecord)
        .options(joinedload(KFoldValidationRecord.mining_model))
        .where(KFoldValidationRecord.id == kfold_id)
    )
    return session.scalars(stmt).first()
