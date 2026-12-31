export enum AlgorithmType {
  SPARK_FPGROWTH = "spark_fpgrowth",
  MLXTEND_FPGROWTH = "mlxtend_fpgrowth",
  MLXTEND_APRIORI = "mlxtend_apriori",
}

export enum DiscretizationMethod {
  QUANTILE = "quantile",
  EQUAL_WIDTH = "equal_width",
  SUPERVISED_TREE = "supervised_tree",
}

export enum MiningPreset {
  CONSERVATIVE = "conservative",
  BALANCED = "balanced",
  EXPLORATORY = "exploratory",
  CUSTOM = "custom",
}

export enum DetectionVerdict {
  PREDICTED_ATTACK = "predicted_attack",
  NO_ALERT = "no_alert",
  UNCOVERED = "uncovered",
}

export enum ConflictResolutionStrategy {
  CONFIDENCE_LIFT_SUPPORT = "confidence_lift_support",
  LIFT_CONFIDENCE_SUPPORT = "lift_confidence_support",
  SUPPORT_CONFIDENCE_LIFT = "support_confidence_lift",
  CMAR_WEIGHTED_VOTING = "cmar_weighted_voting",
}

export enum ReportFormat {
  CSV = "csv",
  JSON = "json",
  PDF = "pdf",
}

export enum ReportEntityType {
  MINING_MODEL = "mining_model",
  EVALUATION = "evaluation",
  DETECTION = "detection",
}

export enum RuleSortField {
  LIFT = "lift",
  CONFIDENCE = "confidence",
  SUPPORT = "support",
  ITEM_COUNT = "item_count",
  MATCH_COUNT = "match_count",
}

export enum SortDirection {
  ASC = "asc",
  DESC = "desc",
}

export enum AttackCategory {
  NORMAL = "normal",
  DOS = "dos",
  DDOS = "ddos",
  BRUTE_FORCE = "brute_force",
  WEB_ATTACK = "web_attack",
  BOTNET = "botnet",
  INFILTRATION = "infiltration",
}

export enum SeverityLevel {
  NORMAL = "normal",
  MEDIUM = "medium",
  HIGH = "high",
  CRITICAL = "critical",
}

export enum FeatureGroup {
  PROTOCOL_PORT = "protocol_port",
  FLOW_TIMING = "flow_timing",
  TRAFFIC_RATE = "traffic_rate",
  PAYLOAD_VOLUME = "payload_volume",
  TCP_FLAGS = "tcp_flags",
}

export enum GlossaryTabMode {
  LABELS = "labels",
  FEATURES = "features",
}

export interface GlossaryLocalizedLabelCopy {
  title: string;
  summary: string;
  signature: string;
  mitigation: string;
}

export interface GlossaryLabelItem {
  label: string;
  category: AttackCategory;
  severity: SeverityLevel;
  common_ports: string[];
  vi: GlossaryLocalizedLabelCopy;
  en: GlossaryLocalizedLabelCopy;
  record_count: number;
  percentage: number;
}

export interface GlossaryLocalizedFeatureCopy {
  title: string;
  description: string;
  detection_role: string;
}

export interface GlossaryFeatureItem {
  name: string;
  group: FeatureGroup;
  vi: GlossaryLocalizedFeatureCopy;
  en: GlossaryLocalizedFeatureCopy;
  unit: string;
  is_numeric: boolean;
  min_value: number | null;
  max_value: number | null;
  median_value: number | null;
  distinct_count: number | null;
}

export interface GlossaryResponse {
  dataset_name: string;
  total_records: number;
  labels: GlossaryLabelItem[];
  features: GlossaryFeatureItem[];
}

export interface DatasetSummary {
  id: number;
  slug: string;
  name: string;
  source_repo: string;
  raw_shard_count: number;
  total_records: number;
  total_features: number;
  missing_cell_ratio: number;
  corrupt_value_ratio: number;
  file_size_bytes: number;
  label_column: string;
  class_count: number;
  profiled_at: string;
}

export interface FeatureStatItem {
  name: string;
  display_name: string;
  data_type: string;
  is_numeric: boolean;
  is_recommended: boolean;
  missing_count: number;
  missing_ratio: number;
  infinite_count: number;
  zero_count: number;
  distinct_count: number;
  min_value: number | null;
  max_value: number | null;
  mean_value: number | null;
  std_value: number | null;
  median_value: number | null;
}

export interface HistogramBin {
  label: string;
  range_min: number;
  range_max: number;
  count: number;
}

export interface FeatureHistogram {
  feature: string;
  display_name: string;
  unit: string;
  bins: HistogramBin[];
}

export interface LabelDistributionItem {
  label: string;
  count: number;
  percentage: number;
  is_benign: boolean;
}

export interface DatasetStatsResponse {
  dataset: DatasetSummary;
  label_distribution: LabelDistributionItem[];
  top_traffic_types: LabelDistributionItem[];
  feature_statistics: FeatureStatItem[];
  feature_histograms: FeatureHistogram[];
  recommended_features: string[];
  all_selectable_features: string[];
}

export interface MiningPresetConfig {
  preset: MiningPreset;
  min_support: number;
  min_confidence: number;
  min_lift: number;
  max_rule_length: number;
  bin_count: number;
  discretization_method: DiscretizationMethod;
}

export interface RunMiningPayload {
  dataset_id: number;
  model_name: string;
  algorithm: AlgorithmType;
  preset: MiningPreset;
  selected_features: string[];
  discretization_method: DiscretizationMethod;
  bin_count: number;
  train_ratio: number;
  random_seed: number;
  min_support: number;
  min_confidence: number;
  min_lift: number;
  max_rule_length: number;
  include_benign_rules: boolean;
  class_balanced_mining: boolean;
  enable_cba_pruning: boolean;
  hierarchical_two_stage: boolean;
}

export interface MiningModelSummary {
  id: number;
  dataset_id: number;
  mining_job_id: number;
  name: string;
  version: string;
  algorithm: AlgorithmType;
  preset: MiningPreset;
  discretization_method: DiscretizationMethod;
  bin_count: number;
  train_ratio: number;
  min_support: number;
  min_confidence: number;
  min_lift: number;
  max_rule_length: number;
  class_balanced_mining: boolean;
  enable_cba_pruning: boolean;
  hierarchical_two_stage: boolean;
  selected_features: string[];
  rule_count: number;
  attack_rule_count: number;
  benign_rule_count: number;
  avg_confidence: number;
  max_lift: number;
  mining_duration_seconds: number;
  created_at: string;
}

export interface MiningModelDetail extends MiningModelSummary {
  discretization_thresholds: Record<
    string,
    {
      feature: string;
      display_name: string;
      item_prefix: string;
      is_numeric: boolean;
      method: string;
      edges?: number[];
      labels?: string[];
      categories?: string[];
      median_impute?: number;
      train_min?: number;
      train_max?: number;
    }
  >;
  item_encoding_map: Record<
    string,
    { feature: string; display_name: string; bucket: string; range: string }
  >;
  input_schema: Record<string, string>;
}

export interface AssociationRuleItem {
  id: number;
  mining_model_id: number;
  rule_code: string;
  antecedents: string[];
  antecedent_features: string[];
  consequent_item: string;
  consequent_label: string;
  is_attack_rule: boolean;
  item_count: number;
  support: number;
  confidence: number;
  lift: number;
  conviction: number;
  match_count: number;
}

export interface AssociationRuleListResponse {
  model_id: number;
  total: number;
  page: number;
  page_size: number;
  available_labels: string[];
  available_features: string[];
  rules: AssociationRuleItem[];
}

export interface AttackGroupComparisonItem {
  attack_label: string;
  rule_count: number;
  avg_support: number;
  avg_confidence: number;
  avg_lift: number;
  max_lift: number;
  max_item_count: number;
  top_features: string[];
  top_rule_code: string | null;
}

export interface AttackGroupComparisonResponse {
  model_id: number;
  groups: AttackGroupComparisonItem[];
}

export interface ClassMetricRow {
  label: string;
  support_count: number;
  precision: number;
  recall: number;
  f1_score: number;
}

export interface BaselineComparisonItem {
  model_key: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  macro_f1: number;
  false_positive_rate: number;
  coverage: number;
  training_seconds: number;
}

export interface EvaluationItem {
  id: number;
  mining_model_id: number;
  model_name: string;
  model_version: string;
  min_support: number;
  min_confidence: number;
  rule_count: number;
  mining_duration_seconds: number;
  conflict_strategy: ConflictResolutionStrategy;
  test_record_count: number;
  covered_count: number;
  uncovered_count: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  macro_f1: number;
  false_positive_rate: number;
  coverage: number;
  per_class_metrics: ClassMetricRow[];
  confusion_matrix: {
    actual_labels: string[];
    predicted_labels: string[];
    matrix: number[][];
  };
  verdict_breakdown: Record<string, number>;
  top_triggered_rules: Array<{
    rule_code: string;
    consequent_label: string;
    antecedents: string[];
    support: number;
    confidence: number;
    lift: number;
    matched_records: number;
    test_hit_count: number;
    test_correct_count: number;
    test_precision: number;
  }>;
  baseline_comparisons: BaselineComparisonItem[];
  duration_seconds: number;
  created_at: string;
}

export interface FoldMetricItem {
  fold: number;
  train_size: number;
  val_size: number;
  rule_count: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  macro_f1: number;
  false_positive_rate: number;
  coverage: number;
  duration_seconds: number;
}

export interface KFoldValidationItem {
  id: number;
  mining_model_id: number;
  model_name: string;
  model_version: string;
  algorithm: string;
  class_balanced_mining: boolean;
  n_splits: number;
  conflict_strategy: ConflictResolutionStrategy;
  mean_accuracy: number;
  std_accuracy: number;
  mean_precision: number;
  std_precision: number;
  mean_recall: number;
  std_recall: number;
  mean_f1_score: number;
  std_f1_score: number;
  mean_macro_f1: number;
  std_macro_f1: number;
  mean_fpr: number;
  std_fpr: number;
  mean_coverage: number;
  std_coverage: number;
  fold_metrics: FoldMetricItem[];
  duration_seconds: number;
  created_at: string;
}

export interface SchemaValidationReport {
  is_valid: boolean;
  file_format_valid: boolean;
  total_columns: number;
  total_rows: number;
  required_features: string[];
  missing_columns: string[];
  type_mismatches: Array<{
    column: string;
    expected_type: string;
    observed_type: string;
    invalid_rows: number;
  }>;
  unsupported_columns: string[];
  null_cell_count: number;
  nan_cell_count: number;
  infinite_cell_count: number;
  has_label_column: boolean;
  errors: string[];
  warnings: string[];
}

export interface TriggeredRuleSummaryItem {
  rule_code: string;
  consequent_label: string;
  antecedents: string[];
  support: number;
  confidence: number;
  lift: number;
  matched_records: number;
}

export interface UploadDetectionSummary {
  id: number;
  mining_model_id: number;
  model_name: string;
  original_filename: string;
  file_size_bytes: number;
  status: string;
  has_ground_truth_label: boolean;
  conflict_strategy: ConflictResolutionStrategy;
  validation_report: SchemaValidationReport;
  total_flows: number;
  suspicious_flows: number;
  normal_flows: number;
  uncovered_flows: number;
  triggered_rules_summary: TriggeredRuleSummaryItem[];
  attack_distribution: Record<string, number>;
  labeled_metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
  } | null;
  duration_seconds: number;
  created_at: string;
}

export interface DetectionFlowItem {
  id: number;
  row_index: number;
  flow_identifier: string;
  src_ip: string | null;
  dst_ip: string | null;
  protocol: string | null;
  verdict: DetectionVerdict;
  predicted_label: string;
  actual_label: string | null;
  matched_rule_code: string | null;
  matched_rule_support: number | null;
  matched_rule_confidence: number | null;
  matched_rule_lift: number | null;
  matched_antecedents: string[];
  triggered_rules: Array<{
    rule_code: string;
    consequent_label: string;
    antecedents: string[];
    support: number;
    confidence: number;
    lift: number;
  }>;
  discretized_items: string[];
  raw_feature_snapshot: Record<string, string | number | null>;
}

export interface DetectionFlowListResponse {
  upload_job_id: number;
  total: number;
  page: number;
  page_size: number;
  available_labels: string[];
  flows: DetectionFlowItem[];
}

export interface ReportHistoryItem {
  report_id: string;
  entity_type: ReportEntityType;
  entity_id: number;
  title: string;
  subtitle: string;
  status: string;
  primary_metric_label: string;
  primary_metric_value: string;
  secondary_metric_label: string;
  secondary_metric_value: string;
  created_at: string;
}

export interface OverviewData {
  total_datasets: number;
  total_records: number;
  total_features: number;
  total_mining_runs: number;
  total_models: number;
  total_rules: number;
  total_evaluations: number;
  total_upload_jobs: number;
  total_suspicious_flows: number;
  latest_model: {
    id: number;
    name: string;
    version: string;
    algorithm: string;
    preset: string;
    rule_count: number;
    max_lift: number;
    avg_confidence: number;
    created_at: string;
  } | null;
  latest_evaluation: {
    id: number;
    model_name: string;
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    macro_f1: number;
    coverage: number;
    false_positive_rate: number;
  } | null;
  attack_distribution: LabelDistributionItem[];
  recent_mining_jobs: Array<{
    id: number;
    model_name: string;
    algorithm: string;
    preset: string;
    status: string;
    rule_count: number;
    duration_seconds: number;
    started_at: string;
  }>;
  recent_detections: Array<{
    id: number;
    filename: string;
    status: string;
    total_flows: number;
    suspicious_flows: number;
    normal_flows: number;
    uncovered_flows: number;
    created_at: string;
  }>;
  model_performance_trend: Array<{
    evaluation_id: number;
    model_name: string;
    accuracy: number;
    f1_score: number;
    macro_f1: number;
    coverage: number;
  }>;
}
