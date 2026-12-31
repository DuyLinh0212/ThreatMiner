from datetime import datetime
from pydantic import BaseModel

from app.core.enums import ReportEntityType


class ReportHistoryItem(BaseModel):
    report_id: str
    entity_type: ReportEntityType
    entity_id: int
    title: str
    subtitle: str
    status: str
    primary_metric_label: str
    primary_metric_value: str
    secondary_metric_label: str
    secondary_metric_value: str
    created_at: datetime


class ReportListResponse(BaseModel):
    total: int
    items: list[ReportHistoryItem]


class OverviewResponse(BaseModel):
    total_datasets: int
    total_records: int
    total_features: int
    total_mining_runs: int
    total_models: int
    total_rules: int
    total_evaluations: int
    total_upload_jobs: int
    total_suspicious_flows: int
    latest_model: dict | None = None
    latest_evaluation: dict | None = None
    attack_distribution: list[dict]
    recent_mining_jobs: list[dict]
    recent_detections: list[dict]
    model_performance_trend: list[dict]
