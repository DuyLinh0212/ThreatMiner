from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_database_session
from app.core.feature_catalog import DEFAULT_RECOMMENDED_FEATURES
from app.models.entities import DatasetRecord
from app.repositories.dataset_repository import get_dataset_by_id, list_all_datasets
from app.schemas.dataset_schemas import (
    DatasetStatsResponse,
    DatasetSummaryResponse,
    FeatureHistogram,
    FeatureStatItem,
    LabelDistributionItem,
)
from app.services.dataset_profiler_service import profile_parquet_dataset_with_polars

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


def _serialize_dataset_summary(record: DatasetRecord) -> DatasetSummaryResponse:
    classes = record.label_distribution.get("classes", [])
    return DatasetSummaryResponse(
        id=record.id,
        slug=record.slug,
        name=record.name,
        source_repo=record.source_repo,
        raw_shard_count=record.raw_shard_count,
        total_records=record.total_records,
        total_features=record.total_features,
        missing_cell_ratio=record.missing_cell_ratio,
        corrupt_value_ratio=record.corrupt_value_ratio,
        file_size_bytes=record.file_size_bytes,
        label_column=record.label_column,
        class_count=len(classes),
        profiled_at=record.profiled_at,
    )


@router.get("", response_model=list[DatasetSummaryResponse])
def get_available_datasets(
    session: Session = Depends(get_database_session),
) -> list[DatasetSummaryResponse]:
    datasets = list_all_datasets(session)
    return [_serialize_dataset_summary(record) for record in datasets]


@router.get("/{dataset_id}/stats", response_model=DatasetStatsResponse)
def get_dataset_stats_by_id(
    dataset_id: int,
    feature_search: str | None = Query(default=None),
    numeric_only: bool = Query(default=False),
    recommended_only: bool = Query(default=False),
    session: Session = Depends(get_database_session),
) -> DatasetStatsResponse:
    record = get_dataset_by_id(session, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    raw_classes = record.label_distribution.get("classes", [])
    label_dist = [LabelDistributionItem(**item) for item in raw_classes]
    top_traffic = label_dist[:10]

    raw_features = record.feature_statistics.get("features", [])
    all_selectable = [f["name"] for f in raw_features]
    recommended = [
        f for f in DEFAULT_RECOMMENDED_FEATURES if f in set(all_selectable)
    ]

    filtered_features = []
    search_lower = feature_search.strip().lower() if feature_search else ""
    for feat in raw_features:
        if numeric_only and not feat.get("is_numeric", False):
            continue
        if recommended_only and not feat.get("is_recommended", False):
            continue
        if search_lower:
            haystack = f"{feat['name']} {feat['display_name']}".lower()
            if search_lower not in haystack:
                continue
        filtered_features.append(FeatureStatItem(**feat))

    raw_histograms = record.feature_histograms.get("histograms", [])
    histograms = [FeatureHistogram(**hist) for hist in raw_histograms]

    return DatasetStatsResponse(
        dataset=_serialize_dataset_summary(record),
        label_distribution=label_dist,
        top_traffic_types=top_traffic,
        feature_statistics=filtered_features,
        feature_histograms=histograms,
        recommended_features=recommended,
        all_selectable_features=all_selectable,
    )


@router.post("/profile-local", response_model=DatasetSummaryResponse)
def reprofile_local_parquet_dataset(
    session: Session = Depends(get_database_session),
) -> DatasetSummaryResponse:
    parquet_path = (
        settings.resolve_storage_path(settings.data_processed_dir)
        / "bccc_cse_cic_ids2018.parquet"
    )
    if not parquet_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Local dataset parquet not found. Run dataset download first.",
        )
    record = profile_parquet_dataset_with_polars(session=session, parquet_path=parquet_path)
    return _serialize_dataset_summary(record)
