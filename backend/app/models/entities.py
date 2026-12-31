from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DatasetRecord(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_repo: Mapped[str] = mapped_column(String(255), nullable=False)
    parquet_path: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_shard_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_features: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    missing_cell_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    corrupt_value_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    label_column: Mapped[str] = mapped_column(String(100), default="label", nullable=False)
    label_distribution: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    feature_statistics: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    feature_histograms: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    schema_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    profiled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    mining_jobs: Mapped[list["MiningJobRecord"]] = relationship(back_populates="dataset")
    mining_models: Mapped[list["MiningModelRecord"]] = relationship(back_populates="dataset")


class MiningJobRecord(Base):
    __tablename__ = "mining_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(50), nullable=False)
    preset: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    train_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    test_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    dataset: Mapped["DatasetRecord"] = relationship(back_populates="mining_jobs")
    mining_model: Mapped["MiningModelRecord | None"] = relationship(
        back_populates="mining_job", uselist=False
    )


class MiningModelRecord(Base):
    __tablename__ = "mining_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    mining_job_id: Mapped[int] = mapped_column(
        ForeignKey("mining_jobs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(50), nullable=False)
    preset: Mapped[str] = mapped_column(String(50), nullable=False)
    discretization_method: Mapped[str] = mapped_column(String(50), nullable=False)
    bin_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    train_ratio: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    random_seed: Mapped[int] = mapped_column(Integer, default=42, nullable=False)
    min_support: Mapped[float] = mapped_column(Float, nullable=False)
    min_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    min_lift: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    max_rule_length: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    class_balanced_mining: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enable_cba_pruning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hierarchical_two_stage: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    selected_features: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    discretization_thresholds: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    item_encoding_map: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    input_schema: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    train_split_path: Mapped[str] = mapped_column(String(500), nullable=False)
    test_split_path: Mapped[str] = mapped_column(String(500), nullable=False)
    rule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attack_rule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    benign_rule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_lift: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    mining_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    dataset: Mapped["DatasetRecord"] = relationship(back_populates="mining_models")
    mining_job: Mapped["MiningJobRecord"] = relationship(back_populates="mining_model")
    rules: Mapped[list["AssociationRuleRecord"]] = relationship(
        back_populates="mining_model", cascade="all, delete-orphan"
    )
    evaluations: Mapped[list["EvaluationRecord"]] = relationship(
        back_populates="mining_model", cascade="all, delete-orphan"
    )
    kfold_validations: Mapped[list["KFoldValidationRecord"]] = relationship(
        back_populates="mining_model", cascade="all, delete-orphan"
    )
    upload_jobs: Mapped[list["UploadJobRecord"]] = relationship(
        back_populates="mining_model", cascade="all, delete-orphan"
    )


class AssociationRuleRecord(Base):
    __tablename__ = "association_rules"
    __table_args__ = (
        Index("ix_rules_model_consequent", "mining_model_id", "consequent_label"),
        Index("ix_rules_model_lift", "mining_model_id", "lift"),
        Index("ix_rules_model_confidence", "mining_model_id", "confidence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mining_model_id: Mapped[int] = mapped_column(
        ForeignKey("mining_models.id", ondelete="CASCADE"), nullable=False
    )
    rule_code: Mapped[str] = mapped_column(String(40), nullable=False)
    antecedents: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    antecedent_features: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    consequent_item: Mapped[str] = mapped_column(String(160), nullable=False)
    consequent_label: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    is_attack_rule: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    item_count: Mapped[int] = mapped_column(Integer, nullable=False)
    support: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    lift: Mapped[float] = mapped_column(Float, nullable=False)
    conviction: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    match_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    mining_model: Mapped["MiningModelRecord"] = relationship(back_populates="rules")


class EvaluationRecord(Base):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mining_model_id: Mapped[int] = mapped_column(
        ForeignKey("mining_models.id", ondelete="CASCADE"), nullable=False
    )
    conflict_strategy: Mapped[str] = mapped_column(String(60), nullable=False)
    test_record_count: Mapped[int] = mapped_column(Integer, nullable=False)
    covered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    uncovered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    macro_f1: Mapped[float] = mapped_column(Float, nullable=False)
    false_positive_rate: Mapped[float] = mapped_column(Float, nullable=False)
    coverage: Mapped[float] = mapped_column(Float, nullable=False)
    per_class_metrics: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confusion_matrix: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    verdict_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    top_triggered_rules: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    baseline_comparisons: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    mining_model: Mapped["MiningModelRecord"] = relationship(back_populates="evaluations")


class KFoldValidationRecord(Base):
    __tablename__ = "kfold_validations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mining_model_id: Mapped[int] = mapped_column(
        ForeignKey("mining_models.id", ondelete="CASCADE"), nullable=False
    )
    n_splits: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    conflict_strategy: Mapped[str] = mapped_column(String(60), nullable=False)
    mean_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    std_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    mean_precision: Mapped[float] = mapped_column(Float, nullable=False)
    std_precision: Mapped[float] = mapped_column(Float, nullable=False)
    mean_recall: Mapped[float] = mapped_column(Float, nullable=False)
    std_recall: Mapped[float] = mapped_column(Float, nullable=False)
    mean_f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    std_f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    mean_macro_f1: Mapped[float] = mapped_column(Float, nullable=False)
    std_macro_f1: Mapped[float] = mapped_column(Float, nullable=False)
    mean_fpr: Mapped[float] = mapped_column(Float, nullable=False)
    std_fpr: Mapped[float] = mapped_column(Float, nullable=False)
    mean_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    std_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    fold_metrics: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    mining_model: Mapped["MiningModelRecord"] = relationship(back_populates="kfold_validations")


class UploadJobRecord(Base):
    __tablename__ = "upload_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mining_model_id: Mapped[int] = mapped_column(
        ForeignKey("mining_models.id", ondelete="CASCADE"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    has_ground_truth_label: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    conflict_strategy: Mapped[str] = mapped_column(String(60), nullable=False)
    validation_report: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    total_flows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    suspicious_flows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    normal_flows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    uncovered_flows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    triggered_rules_summary: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    attack_distribution: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    labeled_metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    mining_model: Mapped["MiningModelRecord"] = relationship(back_populates="upload_jobs")
    detection_results: Mapped[list["DetectionResultRecord"]] = relationship(
        back_populates="upload_job", cascade="all, delete-orphan"
    )


class DetectionResultRecord(Base):
    __tablename__ = "detection_results"
    __table_args__ = (
        Index("ix_detection_upload_verdict", "upload_job_id", "verdict"),
        Index("ix_detection_upload_label", "upload_job_id", "predicted_label"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_job_id: Mapped[int] = mapped_column(
        ForeignKey("upload_jobs.id", ondelete="CASCADE"), nullable=False
    )
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    flow_identifier: Mapped[str] = mapped_column(String(200), nullable=False)
    src_ip: Mapped[str | None] = mapped_column(String(80), nullable=True)
    dst_ip: Mapped[str | None] = mapped_column(String(80), nullable=True)
    protocol: Mapped[str | None] = mapped_column(String(40), nullable=True)
    verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(120), nullable=False)
    actual_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    matched_rule_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    matched_rule_support: Mapped[float | None] = mapped_column(Float, nullable=True)
    matched_rule_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    matched_rule_lift: Mapped[float | None] = mapped_column(Float, nullable=True)
    matched_antecedents: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    triggered_rules: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    discretized_items: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    raw_feature_snapshot: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    upload_job: Mapped["UploadJobRecord"] = relationship(back_populates="detection_results")
