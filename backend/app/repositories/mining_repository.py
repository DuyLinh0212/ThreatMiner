from sqlalchemy import String, asc, cast, desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import RuleSortField, SortDirection
from app.models.entities import AssociationRuleRecord, MiningJobRecord, MiningModelRecord
from app.schemas.mining_schemas import RuleQueryFilters


def create_mining_job_record(session: Session, payload: dict) -> MiningJobRecord:
    job = MiningJobRecord(**payload)
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def update_mining_job_record(
    session: Session, job: MiningJobRecord, updates: dict
) -> MiningJobRecord:
    for key, value in updates.items():
        setattr(job, key, value)
    session.commit()
    session.refresh(job)
    return job


def list_mining_jobs(session: Session, limit: int = 50) -> list[MiningJobRecord]:
    stmt = select(MiningJobRecord).order_by(MiningJobRecord.started_at.desc()).limit(limit)
    return list(session.scalars(stmt).all())


def get_mining_job_by_id(session: Session, job_id: int) -> MiningJobRecord | None:
    return session.get(MiningJobRecord, job_id)


def save_mining_model_with_rules(
    session: Session,
    model_payload: dict,
    rules_payload: list[dict],
) -> MiningModelRecord:
    model = MiningModelRecord(**model_payload)
    session.add(model)
    session.flush()

    rule_objects = [
        AssociationRuleRecord(mining_model_id=model.id, **rule_data)
        for rule_data in rules_payload
    ]
    if rule_objects:
        session.bulk_save_objects(rule_objects)

    session.commit()
    session.refresh(model)
    return model


def list_mining_models(session: Session) -> list[MiningModelRecord]:
    stmt = select(MiningModelRecord).order_by(MiningModelRecord.created_at.desc())
    return list(session.scalars(stmt).all())


def get_mining_model_by_id(session: Session, model_id: int) -> MiningModelRecord | None:
    return session.get(MiningModelRecord, model_id)


def delete_mining_model_by_id(session: Session, model_id: int) -> bool:
    model = session.get(MiningModelRecord, model_id)
    if not model:
        return False
    session.delete(model)
    session.commit()
    return True


def count_models_by_dataset(session: Session, dataset_id: int) -> int:
    stmt = select(func.count(MiningModelRecord.id)).where(
        MiningModelRecord.dataset_id == dataset_id
    )
    return int(session.scalar(stmt) or 0)


def get_all_rules_for_model(session: Session, model_id: int) -> list[AssociationRuleRecord]:
    stmt = (
        select(AssociationRuleRecord)
        .where(AssociationRuleRecord.mining_model_id == model_id)
        .order_by(desc(AssociationRuleRecord.confidence), desc(AssociationRuleRecord.lift))
    )
    return list(session.scalars(stmt).all())


def query_association_rules_by_model(
    session: Session,
    model_id: int,
    filters: RuleQueryFilters,
) -> tuple[list[AssociationRuleRecord], int, list[str], list[str]]:
    base_stmt = select(AssociationRuleRecord).where(
        AssociationRuleRecord.mining_model_id == model_id
    )
    filtered_stmt = _apply_rule_filters(base_stmt, filters)

    total = int(
        session.scalar(select(func.count()).select_from(filtered_stmt.subquery())) or 0
    )

    sort_col = _resolve_rule_sort_column(filters.sort_by)
    order_expr = desc(sort_col) if filters.sort_order == SortDirection.DESC else asc(sort_col)
    offset = (filters.page - 1) * filters.page_size

    rows = list(
        session.scalars(
            filtered_stmt.order_by(order_expr, desc(AssociationRuleRecord.confidence))
            .offset(offset)
            .limit(filters.page_size)
        ).all()
    )

    labels_stmt = (
        select(AssociationRuleRecord.consequent_label)
        .where(AssociationRuleRecord.mining_model_id == model_id)
        .distinct()
        .order_by(AssociationRuleRecord.consequent_label)
    )
    available_labels = list(session.scalars(labels_stmt).all())

    model = session.get(MiningModelRecord, model_id)
    available_features = list(model.selected_features) if model else []
    return rows, total, available_labels, available_features


def _apply_rule_filters(stmt, filters: RuleQueryFilters):
    if filters.attack_label:
        stmt = stmt.where(AssociationRuleRecord.consequent_label == filters.attack_label)
    if filters.attack_only:
        stmt = stmt.where(AssociationRuleRecord.is_attack_rule.is_(True))
    if filters.min_support is not None:
        stmt = stmt.where(AssociationRuleRecord.support >= filters.min_support)
    if filters.min_confidence is not None:
        stmt = stmt.where(AssociationRuleRecord.confidence >= filters.min_confidence)
    if filters.min_lift is not None:
        stmt = stmt.where(AssociationRuleRecord.lift >= filters.min_lift)
    if filters.min_items is not None:
        stmt = stmt.where(AssociationRuleRecord.item_count >= filters.min_items)
    if filters.feature:
        feature_token = f'"{filters.feature}"'
        stmt = stmt.where(
            cast(AssociationRuleRecord.antecedent_features, String).ilike(f"%{feature_token}%")
        )
    if filters.search:
        term = f"%{filters.search.strip()}%"
        stmt = stmt.where(
            or_(
                AssociationRuleRecord.rule_code.ilike(term),
                AssociationRuleRecord.consequent_label.ilike(term),
                cast(AssociationRuleRecord.antecedents, String).ilike(term),
                cast(AssociationRuleRecord.antecedent_features, String).ilike(term),
            )
        )
    return stmt


def _resolve_rule_sort_column(sort_by: RuleSortField):
    mapping = {
        RuleSortField.LIFT: AssociationRuleRecord.lift,
        RuleSortField.CONFIDENCE: AssociationRuleRecord.confidence,
        RuleSortField.SUPPORT: AssociationRuleRecord.support,
        RuleSortField.ITEM_COUNT: AssociationRuleRecord.item_count,
        RuleSortField.MATCH_COUNT: AssociationRuleRecord.match_count,
    }
    return mapping.get(sort_by, AssociationRuleRecord.lift)
