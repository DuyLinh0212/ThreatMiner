import {
  AssociationRuleListResponse,
  AttackCategory,
  AttackGroupComparisonResponse,
  ConflictResolutionStrategy,
  DatasetStatsResponse,
  DatasetSummary,
  DetectionFlowListResponse,
  DetectionVerdict,
  EvaluationItem,
  FeatureGroup,
  GlossaryResponse,
  KFoldValidationItem,
  MiningModelDetail,
  MiningModelSummary,
  MiningPresetConfig,
  OverviewData,
  ReportEntityType,
  ReportFormat,
  ReportHistoryItem,
  RuleSortField,
  RunMiningPayload,
  SeverityLevel,
  SortDirection,
  UploadDetectionSummary,
} from "@/types/threatminer";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function fetchJsonFromApi<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) {
        message = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // Ignore parse failure
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

export function buildApiDownloadUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}

export function getDashboardOverview(): Promise<OverviewData> {
  return fetchJsonFromApi<OverviewData>("/api/overview");
}

export function getAvailableDatasets(): Promise<DatasetSummary[]> {
  return fetchJsonFromApi<DatasetSummary[]>("/api/datasets");
}

export function getDatasetStatsById(
  datasetId: number,
  params?: { featureSearch?: string; numericOnly?: boolean; recommendedOnly?: boolean }
): Promise<DatasetStatsResponse> {
  const query = new URLSearchParams();
  if (params?.featureSearch) query.set("feature_search", params.featureSearch);
  if (params?.numericOnly) query.set("numeric_only", "true");
  if (params?.recommendedOnly) query.set("recommended_only", "true");
  const qs = query.toString();
  return fetchJsonFromApi<DatasetStatsResponse>(
    `/api/datasets/${datasetId}/stats${qs ? `?${qs}` : ""}`
  );
}

export function triggerDatasetReprofile(): Promise<DatasetSummary> {
  return fetchJsonFromApi<DatasetSummary>("/api/datasets/profile-local", { method: "POST" });
}

export function getMiningPresetConfigs(): Promise<MiningPresetConfig[]> {
  return fetchJsonFromApi<MiningPresetConfig[]>("/api/mining/presets");
}

export function runFpgrowthMiningJob(payload: RunMiningPayload): Promise<MiningModelSummary> {
  return fetchJsonFromApi<MiningModelSummary>("/api/mining/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getSavedMiningModels(): Promise<MiningModelSummary[]> {
  return fetchJsonFromApi<MiningModelSummary[]>("/api/models");
}

export function getMiningModelDetailById(modelId: number): Promise<MiningModelDetail> {
  return fetchJsonFromApi<MiningModelDetail>(`/api/models/${modelId}`);
}

export function deleteSavedMiningModel(modelId: number): Promise<{ deleted: boolean }> {
  return fetchJsonFromApi<{ deleted: boolean }>(`/api/models/${modelId}`, {
    method: "DELETE",
  });
}

export function getAssociationRulesByModel(
  modelId: number,
  params: {
    attackLabel?: string;
    feature?: string;
    search?: string;
    attackOnly?: boolean;
    minSupport?: number;
    minConfidence?: number;
    minLift?: number;
    minItems?: number;
    sortBy?: RuleSortField;
    sortOrder?: SortDirection;
    page?: number;
    pageSize?: number;
  }
): Promise<AssociationRuleListResponse> {
  const query = new URLSearchParams();
  if (params.attackLabel) query.set("attack_label", params.attackLabel);
  if (params.feature) query.set("feature", params.feature);
  if (params.search) query.set("search", params.search);
  if (params.attackOnly) query.set("attack_only", "true");
  if (params.minSupport !== undefined) query.set("min_support", String(params.minSupport));
  if (params.minConfidence !== undefined) query.set("min_confidence", String(params.minConfidence));
  if (params.minLift !== undefined) query.set("min_lift", String(params.minLift));
  if (params.minItems !== undefined) query.set("min_items", String(params.minItems));
  if (params.sortBy) query.set("sort_by", params.sortBy);
  if (params.sortOrder) query.set("sort_order", params.sortOrder);
  if (params.page) query.set("page", String(params.page));
  if (params.pageSize) query.set("page_size", String(params.pageSize));
  return fetchJsonFromApi<AssociationRuleListResponse>(
    `/api/mining/${modelId}/rules?${query.toString()}`
  );
}

export function compareRulesAcrossAttackGroups(
  modelId: number
): Promise<AttackGroupComparisonResponse> {
  return fetchJsonFromApi<AttackGroupComparisonResponse>(
    `/api/mining/${modelId}/compare-attacks`
  );
}

export function getEvaluationHistory(miningModelId?: number): Promise<EvaluationItem[]> {
  const qs = miningModelId ? `?mining_model_id=${miningModelId}` : "";
  return fetchJsonFromApi<EvaluationItem[]>(`/api/evaluation${qs}`);
}

export function runModelEvaluationOnTest(payload: {
  mining_model_id: number;
  conflict_strategy: ConflictResolutionStrategy;
  include_baselines: boolean;
  enable_ml_fallback?: boolean;
}): Promise<EvaluationItem> {
  return fetchJsonFromApi<EvaluationItem>("/api/evaluation/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getKFoldValidationHistory(
  miningModelId?: number
): Promise<KFoldValidationItem[]> {
  const qs = miningModelId ? `?mining_model_id=${miningModelId}` : "";
  return fetchJsonFromApi<KFoldValidationItem[]>(`/api/evaluation/kfold${qs}`);
}

export function runStratifiedKFoldValidation(payload: {
  mining_model_id: number;
  n_splits: number;
  conflict_strategy: ConflictResolutionStrategy;
  enable_ml_fallback?: boolean;
}): Promise<KFoldValidationItem> {
  return fetchJsonFromApi<KFoldValidationItem>("/api/evaluation/kfold", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getCsvDetectionHistory(): Promise<UploadDetectionSummary[]> {
  return fetchJsonFromApi<UploadDetectionSummary[]>("/api/detection");
}

export function getCsvDetectionSummaryById(uploadId: number): Promise<UploadDetectionSummary> {
  return fetchJsonFromApi<UploadDetectionSummary>(`/api/detection/${uploadId}`);
}

export function uploadCsvForThreatDetection(
  file: File,
  miningModelId: number,
  conflictStrategy: ConflictResolutionStrategy,
  enableMlFallback: boolean = false
): Promise<UploadDetectionSummary> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("mining_model_id", String(miningModelId));
  formData.append("conflict_strategy", conflictStrategy);
  formData.append("enable_ml_fallback", String(enableMlFallback));
  return fetchJsonFromApi<UploadDetectionSummary>("/api/detection/upload", {
    method: "POST",
    body: formData,
  });
}

export function getDetectedFlowsByUploadId(
  uploadId: number,
  params: {
    verdict?: DetectionVerdict;
    attackLabel?: string;
    ruleCode?: string;
    search?: string;
    page?: number;
    pageSize?: number;
  }
): Promise<DetectionFlowListResponse> {
  const query = new URLSearchParams();
  if (params.verdict) query.set("verdict", params.verdict);
  if (params.attackLabel) query.set("attack_label", params.attackLabel);
  if (params.ruleCode) query.set("rule_code", params.ruleCode);
  if (params.search) query.set("search", params.search);
  if (params.page) query.set("page", String(params.page));
  if (params.pageSize) query.set("page_size", String(params.pageSize));
  return fetchJsonFromApi<DetectionFlowListResponse>(
    `/api/detection/${uploadId}/flows?${query.toString()}`
  );
}

export function getAnalysisReportHistory(params?: {
  entityType?: ReportEntityType;
  search?: string;
}): Promise<{ total: number; items: ReportHistoryItem[] }> {
  const query = new URLSearchParams();
  if (params?.entityType) query.set("entity_type", params.entityType);
  if (params?.search) query.set("search", params.search);
  const qs = query.toString();
  return fetchJsonFromApi<{ total: number; items: ReportHistoryItem[] }>(
    `/api/reports${qs ? `?${qs}` : ""}`
  );
}

export function getReportExportDownloadUrl(reportId: string, format: ReportFormat): string {
  return buildApiDownloadUrl(`/api/reports/${reportId}/export?format=${format}`);
}

export function getModelRulesExportUrl(modelId: number, format: ReportFormat): string {
  return buildApiDownloadUrl(`/api/mining/${modelId}/export?format=${format}`);
}

export function getSampleTestCsvUrl(modelId: number, includeLabel: boolean): string {
  return buildApiDownloadUrl(
    `/api/detection/sample-csv?model_id=${modelId}&rows=1500&include_label=${includeLabel}`
  );
}

export function getThreatGlossaryCatalog(params?: {
  category?: AttackCategory;
  severity?: SeverityLevel;
  featureGroup?: FeatureGroup;
  search?: string;
}): Promise<GlossaryResponse> {
  const query = new URLSearchParams();
  if (params?.category) query.set("category", params.category);
  if (params?.severity) query.set("severity", params.severity);
  if (params?.featureGroup) query.set("feature_group", params.featureGroup);
  if (params?.search) query.set("search", params.search);
  const qs = query.toString();
  return fetchJsonFromApi<GlossaryResponse>(`/api/knowledge/glossary${qs ? `?${qs}` : ""}`);
}
