from datetime import datetime
from pydantic import BaseModel, Field

from app.core.enums import (
    AlgorithmType,
    DiscretizationMethod,
    JobStatus,
    MiningPreset,
    RuleSortField,
    SortDirection,
)


class MiningPresetConfig(BaseModel):
    preset: MiningPreset
    min_support: float
    min_confidence: float
    min_lift: float
    max_rule_length: int
    bin_count: int
    discretization_method: DiscretizationMethod


class RunMiningRequest(BaseModel):
    dataset_id: int
    model_name: str = Field(min_length=2, max_length=180)
    algorithm: AlgorithmType = AlgorithmType.MLXTEND_FPGROWTH
    preset: MiningPreset = MiningPreset.BALANCED
    selected_features: list[str] = Field(min_length=2, max_length=20)
    discretization_method: DiscretizationMethod = DiscretizationMethod.QUANTILE
    bin_count: int = Field(default=3, ge=2, le=5)
    train_ratio: float = Field(default=0.7, ge=0.5, le=0.9)
    random_seed: int = Field(default=42, ge=1, le=999999)
    min_support: float = Field(default=0.01, gt=0.0, le=1.0)
    min_confidence: float = Field(default=0.65, gt=0.0, le=1.0)
    min_lift: float = Field(default=1.2, ge=0.5, le=100.0)
    max_rule_length: int = Field(default=4, ge=2, le=6)
    include_benign_rules: bool = True
    class_balanced_mining: bool = False
    enable_cba_pruning: bool = False
    hierarchical_two_stage: bool = False


class MiningJobResponse(BaseModel):
    id: int
    dataset_id: int
    model_name: str
    algorithm: AlgorithmType
    preset: MiningPreset
    status: JobStatus
    train_record_count: int
    test_record_count: int
    rule_count: int
    duration_seconds: float
    error_message: str | None = None
    model_id: int | None = None
    started_at: datetime
    completed_at: datetime | None = None


class MiningModelSummary(BaseModel):
    id: int
    dataset_id: int
    mining_job_id: int
    name: str
    version: str
    algorithm: AlgorithmType
    preset: MiningPreset
    discretization_method: DiscretizationMethod
    bin_count: int
    train_ratio: float
    min_support: float
    min_confidence: float
    min_lift: float
    max_rule_length: int
    class_balanced_mining: bool = False
    enable_cba_pruning: bool = False
    hierarchical_two_stage: bool = False
    selected_features: list[str]
    rule_count: int
    attack_rule_count: int
    benign_rule_count: int
    avg_confidence: float
    max_lift: float
    mining_duration_seconds: float
    created_at: datetime


class MiningModelDetail(MiningModelSummary):
    discretization_thresholds: dict
    item_encoding_map: dict
    input_schema: dict


class AssociationRuleItem(BaseModel):
    id: int
    mining_model_id: int
    rule_code: str
    antecedents: list[str]
    antecedent_features: list[str]
    consequent_item: str
    consequent_label: str
    is_attack_rule: bool
    item_count: int
    support: float
    confidence: float
    lift: float
    conviction: float
    match_count: int


class AssociationRuleListResponse(BaseModel):
    model_id: int
    total: int
    page: int
    page_size: int
    available_labels: list[str]
    available_features: list[str]
    rules: list[AssociationRuleItem]


class RuleQueryFilters(BaseModel):
    attack_label: str | None = None
    feature: str | None = None
    search: str | None = None
    attack_only: bool = False
    min_support: float | None = None
    min_confidence: float | None = None
    min_lift: float | None = None
    min_items: int | None = None
    sort_by: RuleSortField = RuleSortField.LIFT
    sort_order: SortDirection = SortDirection.DESC
    page: int = 1
    page_size: int = 25


class AttackGroupComparisonItem(BaseModel):
    attack_label: str
    rule_count: int
    avg_support: float
    avg_confidence: float
    avg_lift: float
    max_lift: float
    max_item_count: int
    top_features: list[str]
    top_rule_code: str | None = None


class AttackGroupComparisonResponse(BaseModel):
    model_id: int
    groups: list[AttackGroupComparisonItem]
