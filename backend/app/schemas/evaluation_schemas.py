from datetime import datetime
from pydantic import BaseModel

from app.core.enums import ConflictResolutionStrategy


class RunEvaluationRequest(BaseModel):
    mining_model_id: int
    conflict_strategy: ConflictResolutionStrategy = (
        ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT
    )
    include_baselines: bool = True
    enable_ml_fallback: bool = False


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


class RunKFoldRequest(BaseModel):
    mining_model_id: int
    n_splits: int = 5
    conflict_strategy: ConflictResolutionStrategy = (
        ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT
    )
    enable_ml_fallback: bool = False


class FoldMetricItem(BaseModel):
    fold: int
    train_size: int
    val_size: int
    rule_count: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    macro_f1: float
    false_positive_rate: float
    coverage: float
    duration_seconds: float


class KFoldValidationResponse(BaseModel):
    id: int
    mining_model_id: int
    model_name: str
    model_version: str
    algorithm: str
    class_balanced_mining: bool
    n_splits: int
    conflict_strategy: ConflictResolutionStrategy
    mean_accuracy: float
    std_accuracy: float
    mean_precision: float
    std_precision: float
    mean_recall: float
    std_recall: float
    mean_f1_score: float
    std_f1_score: float
    mean_macro_f1: float
    std_macro_f1: float
    mean_fpr: float
    std_fpr: float
    mean_coverage: float
    std_coverage: float
    fold_metrics: list[FoldMetricItem]
    duration_seconds: float
    created_at: datetime
