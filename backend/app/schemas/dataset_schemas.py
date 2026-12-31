from datetime import datetime
from pydantic import BaseModel


class DatasetSummaryResponse(BaseModel):
    id: int
    slug: str
    name: str
    source_repo: str
    raw_shard_count: int
    total_records: int
    total_features: int
    missing_cell_ratio: float
    corrupt_value_ratio: float
    file_size_bytes: int
    label_column: str
    class_count: int
    profiled_at: datetime


class FeatureStatItem(BaseModel):
    name: str
    display_name: str
    data_type: str
    is_numeric: bool
    is_recommended: bool
    missing_count: int
    missing_ratio: float
    infinite_count: int
    zero_count: int
    distinct_count: int
    min_value: float | None = None
    max_value: float | None = None
    mean_value: float | None = None
    std_value: float | None = None
    median_value: float | None = None


class HistogramBin(BaseModel):
    label: str
    range_min: float
    range_max: float
    count: int


class FeatureHistogram(BaseModel):
    feature: str
    display_name: str
    unit: str
    bins: list[HistogramBin]


class LabelDistributionItem(BaseModel):
    label: str
    count: int
    percentage: float
    is_benign: bool


class DatasetStatsResponse(BaseModel):
    dataset: DatasetSummaryResponse
    label_distribution: list[LabelDistributionItem]
    top_traffic_types: list[LabelDistributionItem]
    feature_statistics: list[FeatureStatItem]
    feature_histograms: list[FeatureHistogram]
    recommended_features: list[str]
    all_selectable_features: list[str]
