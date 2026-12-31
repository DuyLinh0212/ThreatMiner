from datetime import datetime
from pydantic import BaseModel

from app.core.enums import ConflictResolutionStrategy


class RunEvaluationRequest(BaseModel):
    mining_model_id: int
    conflict_strategy: ConflictResolutionStrategy = (
        ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT
    )
    include_baselines: bool = True


class ClassMetricRow(BaseModel):
    label: str
    support_count: int
    precision: float
    recall: float
    f1_score: float


class BaselineComparisonItem(BaseModel):
    model_key: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    macro_f1: float
    false_positive_rate: float
    coverage: float
    training_seconds: float


class EvaluationResponse(BaseModel):
    id: int
    mining_model_id: int
    model_name: str
    model_version: str
    min_support: float
    min_confidence: float
    rule_count: int
    mining_duration_seconds: float
    conflict_strategy: ConflictResolutionStrategy
    test_record_count: int
    covered_count: int
    uncovered_count: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    macro_f1: float
    false_positive_rate: float
    coverage: float
    per_class_metrics: list[ClassMetricRow]
    confusion_matrix: dict
    verdict_breakdown: dict
    top_triggered_rules: list[dict]
    baseline_comparisons: list[BaselineComparisonItem]
    duration_seconds: float
    created_at: datetime
