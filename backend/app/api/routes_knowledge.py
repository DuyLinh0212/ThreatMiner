from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_database_session
from app.core.feature_catalog import get_feature_unit
from app.core.knowledge_catalog import (
    AttackCategory,
    FEATURE_KNOWLEDGE_CATALOG,
    FeatureGroup,
    LABEL_KNOWLEDGE_CATALOG,
    SeverityLevel,
)
from app.repositories.dataset_repository import list_all_datasets

router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Glossary"])


@router.get("/glossary")
def get_threat_glossary_catalog(
    category: AttackCategory | None = Query(default=None),
    severity: SeverityLevel | None = Query(default=None),
    feature_group: FeatureGroup | None = Query(default=None),
    search: str | None = Query(default=None),
    session: Session = Depends(get_database_session),
) -> dict:
    datasets = list_all_datasets(session)
    primary_ds = datasets[0] if datasets else None

    live_label_map: dict[str, dict] = {}
    live_feature_map: dict[str, dict] = {}
    if primary_ds:
        for item in primary_ds.label_distribution.get("classes", []):
            live_label_map[str(item["label"])] = item
        for feat in primary_ds.feature_statistics.get("features", []):
            live_feature_map[str(feat["name"])] = feat

    term = search.strip().lower() if search else ""

    enriched_labels = []
    for entry in LABEL_KNOWLEDGE_CATALOG:
        if category and entry["category"] != category.value:
            continue
        if severity and entry["severity"] != severity.value:
            continue
        if term:
            haystack = (
                f"{entry['label']} {entry['vi']['title']} {entry['vi']['summary']} "
                f"{entry['en']['title']} {entry['en']['summary']} {' '.join(entry['common_ports'])}"
            ).lower()
            if term not in haystack:
                continue

        live = live_label_map.get(entry["label"], {})
        enriched_labels.append(
            {
                **entry,
                "record_count": int(live.get("count", 0)),
                "percentage": float(live.get("percentage", 0.0)),
            }
        )

    enriched_features = []
    for entry in FEATURE_KNOWLEDGE_CATALOG:
        if feature_group and entry["group"] != feature_group.value:
            continue
        if term:
            haystack = (
                f"{entry['name']} {entry['vi']['title']} {entry['vi']['description']} "
                f"{entry['en']['title']} {entry['en']['description']}"
            ).lower()
            if term not in haystack:
                continue

        live = live_feature_map.get(entry["name"], {})
        enriched_features.append(
            {
                **entry,
                "unit": get_feature_unit(entry["name"]),
                "is_numeric": bool(live.get("is_numeric", True)),
                "min_value": live.get("min_value"),
                "max_value": live.get("max_value"),
                "median_value": live.get("median_value"),
                "distinct_count": live.get("distinct_count"),
            }
        )

    return {
        "dataset_name": primary_ds.name if primary_ds else "BCCC-CSE-CIC-IDS2018",
        "total_records": primary_ds.total_records if primary_ds else 0,
        "labels": enriched_labels,
        "features": enriched_features,
    }
