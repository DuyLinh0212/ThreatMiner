from datetime import datetime, timezone
from pathlib import Path
import math
import numpy as np
import polars as pl
from pyspark.sql import DataFrame as SparkDataFrame
from pyspark.sql import functions as F
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.feature_catalog import (
    DEFAULT_RECOMMENDED_FEATURES,
    HISTOGRAM_FEATURES,
    IDENTIFIER_COLUMNS,
    get_feature_display_name,
    get_feature_unit,
    is_benign_label,
)
from app.models.entities import DatasetRecord
from app.repositories.dataset_repository import upsert_dataset_record
from app.services.spark_session_manager import get_or_create_spark_session


def _format_compact_number(value: float) -> str:
    abs_val = abs(value)
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{value / 1_000:.1f}K"
    if abs_val >= 10:
        return f"{value:.0f}"
    return f"{value:.2f}"


def _build_spark_label_distribution(spark_df: SparkDataFrame, total_rows: int) -> list[dict]:
    rows = (
        spark_df.groupBy("label")
        .count()
        .orderBy(F.desc("count"))
        .collect()
    )
    distribution: list[dict] = []
    for row in rows:
        label_val = str(row["label"]) if row["label"] is not None else "Unknown"
        count = int(row["count"])
        pct = round((count / total_rows) * 100.0, 2) if total_rows > 0 else 0.0
        distribution.append(
            {
                "label": label_val,
                "count": count,
                "percentage": pct,
                "is_benign": is_benign_label(label_val),
            }
        )
    return distribution


def _compute_numeric_feature_stat(
    series: pl.Series, col_name: str, total_rows: int
) -> tuple[dict, int, int]:
    numeric_series = series.cast(pl.Float64, strict=False)
    missing_count = int(numeric_series.null_count())
    is_nan_mask = numeric_series.is_nan()
    is_inf_mask = numeric_series.is_infinite()
    nan_count = int(is_nan_mask.sum() or 0)
    inf_count = int(is_inf_mask.sum() or 0)

    clean = numeric_series.filter(
        numeric_series.is_not_null() & (~is_nan_mask) & (~is_inf_mask)
    )
    zero_count = int((clean == 0).sum() or 0) if clean.len() > 0 else 0

    stat = {
        "name": col_name,
        "display_name": get_feature_display_name(col_name),
        "data_type": str(series.dtype),
        "is_numeric": True,
        "is_recommended": col_name in DEFAULT_RECOMMENDED_FEATURES,
        "missing_count": missing_count + nan_count,
        "missing_ratio": round(((missing_count + nan_count) / max(total_rows, 1)) * 100.0, 4),
        "infinite_count": inf_count,
        "zero_count": zero_count,
        "distinct_count": int(clean.n_unique()) if clean.len() > 0 else 0,
        "min_value": round(float(clean.min()), 4) if clean.len() > 0 else None,
        "max_value": round(float(clean.max()), 4) if clean.len() > 0 else None,
        "mean_value": round(float(clean.mean()), 4) if clean.len() > 0 else None,
        "std_value": round(float(clean.std()), 4) if clean.len() > 1 else 0.0,
        "median_value": round(float(clean.median()), 4) if clean.len() > 0 else None,
    }
    return stat, missing_count + nan_count, inf_count


def _compute_categorical_feature_stat(
    series: pl.Series, col_name: str, total_rows: int
) -> tuple[dict, int]:
    missing_count = int(series.null_count())
    stat = {
        "name": col_name,
        "display_name": get_feature_display_name(col_name),
        "data_type": str(series.dtype),
        "is_numeric": False,
        "is_recommended": col_name in DEFAULT_RECOMMENDED_FEATURES,
        "missing_count": missing_count,
        "missing_ratio": round((missing_count / max(total_rows, 1)) * 100.0, 4),
        "infinite_count": 0,
        "zero_count": 0,
        "distinct_count": int(series.n_unique()),
        "min_value": None,
        "max_value": None,
        "mean_value": None,
        "std_value": None,
        "median_value": None,
    }
    return stat, missing_count


def _build_feature_histogram(df: pl.DataFrame, col_name: str, bin_count: int = 10) -> dict | None:
    if col_name not in df.columns:
        return None
    series = df[col_name].cast(pl.Float64, strict=False)
    clean = series.filter(series.is_not_null() & (~series.is_nan()) & (~series.is_infinite()))
    if clean.len() == 0:
        return None

    arr = clean.to_numpy()
    p01, p99 = float(np.percentile(arr, 1)), float(np.percentile(arr, 99))
    if math.isclose(p01, p99):
        p01, p99 = float(arr.min()), float(arr.max())
    if math.isclose(p01, p99):
        p99 = p01 + 1.0

    clipped = np.clip(arr, p01, p99)
    counts, edges = np.histogram(clipped, bins=bin_count)
    bins = [
        {
            "label": f"{_format_compact_number(float(edges[i]))} - {_format_compact_number(float(edges[i + 1]))}",
            "range_min": round(float(edges[i]), 4),
            "range_max": round(float(edges[i + 1]), 4),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]
    return {
        "feature": col_name,
        "display_name": get_feature_display_name(col_name),
        "unit": get_feature_unit(col_name),
        "bins": bins,
    }


def profile_parquet_dataset_with_spark(
    session: Session,
    parquet_path: Path,
    slug: str = "bccc-cse-cic-ids2018",
    name: str = "BCCC-CSE-CIC-IDS2018",
    raw_shard_count: int = 12,
) -> DatasetRecord:
    if not parquet_path.exists():
        raise FileNotFoundError(f"Dataset parquet not found at {parquet_path}")

    spark = get_or_create_spark_session()
    spark_df = spark.read.parquet(str(parquet_path))
    total_records = int(spark_df.count())
    total_features = len(spark_df.columns)
    label_distribution = _build_spark_label_distribution(spark_df, total_records)

    pl_df = pl.read_parquet(parquet_path)
    feature_stats: list[dict] = []
    schema_metadata: dict[str, str] = {}
    total_missing_cells = 0
    total_corrupt_cells = 0

    for col_name in pl_df.columns:
        series = pl_df[col_name]
        schema_metadata[col_name] = str(series.dtype)
        if col_name == "label":
            continue

        if series.dtype.is_numeric():
            stat, miss_cnt, inf_cnt = _compute_numeric_feature_stat(series, col_name, total_records)
            total_missing_cells += miss_cnt
            total_corrupt_cells += inf_cnt
            feature_stats.append(stat)
        elif col_name not in IDENTIFIER_COLUMNS:
            stat, miss_cnt = _compute_categorical_feature_stat(series, col_name, total_records)
            total_missing_cells += miss_cnt
            feature_stats.append(stat)

    histograms = []
    for feat in HISTOGRAM_FEATURES:
        hist = _build_feature_histogram(pl_df, feat)
        if hist is not None:
            histograms.append(hist)

    total_cells = max(total_records * max(total_features - 1, 1), 1)
    missing_ratio = round((total_missing_cells / total_cells) * 100.0, 4)
    corrupt_ratio = round((total_corrupt_cells / total_cells) * 100.0, 4)

    payload = {
        "slug": slug,
        "name": name,
        "source_repo": settings.hf_dataset_repo,
        "parquet_path": str(parquet_path),
        "raw_shard_count": raw_shard_count,
        "total_records": total_records,
        "total_features": total_features,
        "missing_cell_ratio": missing_ratio,
        "corrupt_value_ratio": corrupt_ratio,
        "file_size_bytes": int(parquet_path.stat().st_size),
        "label_column": "label",
        "label_distribution": {"classes": label_distribution},
        "feature_statistics": {"features": feature_stats},
        "feature_histograms": {"histograms": histograms},
        "schema_metadata": schema_metadata,
        "profiled_at": datetime.now(timezone.utc),
    }
    return upsert_dataset_record(session, payload)
