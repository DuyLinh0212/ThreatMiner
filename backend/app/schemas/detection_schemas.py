from datetime import datetime
from pydantic import BaseModel

from app.core.enums import ConflictResolutionStrategy, DetectionVerdict, JobStatus


class SchemaValidationReport(BaseModel):
    is_valid: bool
    file_format_valid: bool
    total_columns: int
    total_rows: int
    required_features: list[str]
    missing_columns: list[str]
    type_mismatches: list[dict]
    unsupported_columns: list[str]
    null_cell_count: int
    nan_cell_count: int
    infinite_cell_count: int
    has_label_column: bool
    errors: list[str]
    warnings: list[str]


class TriggeredRuleSummaryItem(BaseModel):
    rule_code: str
    consequent_label: str
    antecedents: list[str]
    support: float
    confidence: float
    lift: float
    matched_records: int


class UploadDetectionSummary(BaseModel):
    id: int
    mining_model_id: int
    model_name: str
    original_filename: str
    file_size_bytes: int
    status: JobStatus
    has_ground_truth_label: bool
    conflict_strategy: ConflictResolutionStrategy
    validation_report: SchemaValidationReport
    total_flows: int
    suspicious_flows: int
    normal_flows: int
    uncovered_flows: int
    triggered_rules_summary: list[TriggeredRuleSummaryItem]
    attack_distribution: dict[str, int]
    labeled_metrics: dict | None = None
    duration_seconds: float
    created_at: datetime


class DetectionFlowItem(BaseModel):
    id: int
    row_index: int
    flow_identifier: str
    src_ip: str | None = None
    dst_ip: str | None = None
    protocol: str | None = None
    verdict: DetectionVerdict
    predicted_label: str
    actual_label: str | None = None
    matched_rule_code: str | None = None
    matched_rule_support: float | None = None
    matched_rule_confidence: float | None = None
    matched_rule_lift: float | None = None
    matched_antecedents: list[str]
    triggered_rules: list[dict]
    discretized_items: list[str]
    raw_feature_snapshot: dict


class DetectionFlowListResponse(BaseModel):
    upload_job_id: int
    total: int
    page: int
    page_size: int
    available_labels: list[str]
    flows: list[DetectionFlowItem]
