"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import {
  getCsvDetectionHistory,
  getDetectedFlowsByUploadId,
  getReportExportDownloadUrl,
  getSampleTestCsvUrl,
  getSavedMiningModels,
  uploadCsvForThreatDetection,
} from "@/lib/apiClient";
import {
  formatIntegerCount,
  formatPercentRatio,
  getTrafficBadgeClass,
  TRAFFIC_CHART_PALETTE,
} from "@/lib/formatters";
import {
  ConflictResolutionStrategy,
  DetectionFlowItem,
  DetectionFlowListResponse,
  DetectionVerdict,
  MiningModelSummary,
  ReportFormat,
  UploadDetectionSummary,
} from "@/types/threatminer";
import { EmptyStatePanel, KpiMetricCard } from "@/components/common/UiPrimitives";
import { FlowForensicModal } from "@/components/detection/FlowForensicModal";
import {
  AlertBeaconIcon,
  DownloadFileIcon,
  InspectEyeIcon,
  SearchFieldIcon,
  UploadCloudIcon,
  VerifiedCheckIcon,
} from "@/components/icons/ThreatIcons";

export default function CsvDetectionPage() {
  const { t } = useLanguage();
  const [models, setModels] = useState<MiningModelSummary[]>([]);
  const [history, setHistory] = useState<UploadDetectionSummary[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<number | null>(null);
  const [strategy, setStrategy] = useState<ConflictResolutionStrategy>(
    ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING
  );
  const [enableMlFallback, setEnableMlFallback] = useState<boolean>(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [activeJob, setActiveJob] = useState<UploadDetectionSummary | null>(null);
  const [uploading, setUploading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [flowsData, setFlowsData] = useState<DetectionFlowListResponse | null>(null);
  const [verdictFilter, setVerdictFilter] = useState<string>("");
  const [attackFilter, setAttackFilter] = useState<string>("");
  const [ruleCodeFilter, setRuleCodeFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [page, setPage] = useState<number>(1);
  const [inspectedFlow, setInspectedFlow] = useState<DetectionFlowItem | null>(null);

  const loadDetectionWorkspace = useCallback(async () => {
    const [modelList, jobList] = await Promise.all([
      getSavedMiningModels(),
      getCsvDetectionHistory(),
    ]);
    setModels(modelList);
    setHistory(jobList);
    if (modelList.length > 0 && selectedModelId === null) {
      setSelectedModelId(modelList[0].id);
    }
    if (jobList.length > 0 && !activeJob) {
      setActiveJob(jobList[0]);
    }
  }, [selectedModelId, activeJob]);

  useEffect(() => {
    void loadDetectionWorkspace();
  }, [loadDetectionWorkspace]);

  const loadFlowsForActiveJob = useCallback(async () => {
    if (!activeJob || activeJob.status !== "completed") {
      setFlowsData(null);
      return;
    }
    const res = await getDetectedFlowsByUploadId(activeJob.id, {
      verdict: (verdictFilter as DetectionVerdict) || undefined,
      attackLabel: attackFilter || undefined,
      ruleCode: ruleCodeFilter || undefined,
      search: searchQuery || undefined,
      page,
      pageSize: 20,
    });
    setFlowsData(res);
  }, [activeJob, verdictFilter, attackFilter, ruleCodeFilter, searchQuery, page]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadFlowsForActiveJob();
    }, 180);
    return () => window.clearTimeout(timer);
  }, [loadFlowsForActiveJob]);

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || selectedModelId === null) return;
    setUploading(true);
    setErrorMsg(null);
    try {
      const result = await uploadCsvForThreatDetection(
        selectedFile,
        selectedModelId,
        strategy,
        enableMlFallback
      );
      const updatedHistory = await getCsvDetectionHistory();
      setHistory(updatedHistory);
      setActiveJob(result);
      setPage(1);
      setVerdictFilter("");
      setAttackFilter("");
      setRuleCodeFilter("");
      setSelectedFile(null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const attackChartData = activeJob
    ? Object.entries(activeJob.attack_distribution).map(([label, count]) => ({
        label,
        count,
      }))
    : [];

  const totalPages = flowsData ? Math.max(1, Math.ceil(flowsData.total / flowsData.page_size)) : 1;

  return (
    <div className="space-y-5">
      <form onSubmit={handleUploadSubmit} className="tm-panel p-5 space-y-4">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <div className="lg:col-span-4">
            <label className="block text-[11px] text-slate-400 mb-1.5">
              {t.detection.selectModel}
            </label>
            <select
              value={selectedModelId ?? ""}
              onChange={(e) => setSelectedModelId(Number(e.target.value))}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.version}) — {m.rule_count} {t.common.rules}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] text-slate-400 mb-1.5">
              {t.evaluation.conflictStrategy}
            </label>
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value as ConflictResolutionStrategy)}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              <option value={ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING}>
                {t.evaluation.strategyCmar}
              </option>
              <option value={ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT}>
                {t.evaluation.strategyConf}
              </option>
              <option value={ConflictResolutionStrategy.LIFT_CONFIDENCE_SUPPORT}>
                {t.evaluation.strategyLift}
              </option>
              <option value={ConflictResolutionStrategy.SUPPORT_CONFIDENCE_LIFT}>
                {t.evaluation.strategySupp}
              </option>
            </select>
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] text-slate-400 mb-1.5">
              {t.detection.historyTitle}
            </label>
            <select
              value={activeJob?.id ?? ""}
              onChange={(e) => {
                const found = history.find((item) => item.id === Number(e.target.value));
                if (found) {
                  setActiveJob(found);
                  setPage(1);
                }
              }}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              {history.length === 0 ? (
                <option value="">{t.common.noData}</option>
              ) : (
                history.map((item) => (
                  <option key={item.id} value={item.id}>
                    #{item.id} · {item.original_filename} ({formatIntegerCount(item.suspicious_flows)} suspicious)
                  </option>
                ))
              )}
            </select>
          </div>
        </div>

        <div className="rounded-xl border border-dashed border-indigo-400/40 bg-[#0B1121] p-4 space-y-3.5">
          <label className="flex items-center gap-3.5 cursor-pointer w-full min-w-0">
            <div className="w-11 h-11 rounded-xl bg-indigo-500/15 border border-indigo-400/30 flex items-center justify-center shrink-0">
              <UploadCloudIcon className="w-6 h-6 text-indigo-300" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold text-slate-100 break-words">
                {selectedFile ? selectedFile.name : t.detection.uploadDropTitle}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5 leading-relaxed">
                {t.detection.uploadDropHint}
              </div>
            </div>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              className="hidden"
            />
          </label>

          <div className="flex flex-wrap items-center justify-between gap-2.5 pt-3 border-t border-[#1A2540]">
            <div className="flex flex-wrap items-center gap-2.5">
              <label className="inline-flex items-center gap-2 text-xs text-sky-200 cursor-pointer mr-2">
                <input
                  type="checkbox"
                  checked={enableMlFallback}
                  onChange={(e) => setEnableMlFallback(e.target.checked)}
                  className="accent-sky-400"
                />
                <span>{t.evaluation.enableMlFallback}</span>
              </label>
              {selectedModelId !== null ? (
                <>
                  <a
                    href={getSampleTestCsvUrl(selectedModelId, false)}
                    className="tm-btn-secondary px-3 py-2 text-[11px] inline-flex items-center gap-1.5 whitespace-nowrap"
                  >
                    <DownloadFileIcon className="w-3.5 h-3.5 shrink-0" />
                    <span>{t.detection.downloadSampleUnlabeled}</span>
                  </a>
                  <a
                    href={getSampleTestCsvUrl(selectedModelId, true)}
                    className="tm-btn-secondary px-3 py-2 text-[11px] inline-flex items-center gap-1.5 whitespace-nowrap"
                  >
                    <DownloadFileIcon className="w-3.5 h-3.5 shrink-0" />
                    <span>{t.detection.downloadSampleLabeled}</span>
                  </a>
                </>
              ) : null}
            </div>
            <button
              type="submit"
              disabled={uploading || !selectedFile || selectedModelId === null}
              className="tm-btn-primary px-4 py-2 text-xs whitespace-nowrap cursor-pointer w-full sm:w-auto"
            >
              {uploading ? t.detection.analyzing : t.detection.analyzeBtn}
            </button>
          </div>
        </div>

        {errorMsg ? (
          <div className="rounded-xl bg-rose-500/15 border border-rose-500/35 px-3.5 py-2.5 text-xs text-rose-200">
            {errorMsg}
          </div>
        ) : null}
      </form>

      {!activeJob ? (
        <EmptyStatePanel message={t.common.noData} />
      ) : (
        <>
          <div
            className={`rounded-xl border p-4 text-xs space-y-2 ${
              activeJob.validation_report.is_valid
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-100"
                : "bg-rose-500/10 border-rose-500/35 text-rose-100"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-semibold">
                {activeJob.validation_report.is_valid ? (
                  <VerifiedCheckIcon className="w-4 h-4 text-emerald-400" />
                ) : (
                  <AlertBeaconIcon className="w-4 h-4 text-rose-400" />
                )}
                <span>
                  {activeJob.original_filename} —{" "}
                  {activeJob.validation_report.is_valid
                    ? t.detection.validationPassed
                    : t.detection.validationFailed}
                </span>
              </div>
              <div className="tm-mono text-[11px] opacity-90">
                {activeJob.validation_report.total_columns} cols · Null:{" "}
                {activeJob.validation_report.null_cell_count} · Inf:{" "}
                {activeJob.validation_report.infinite_cell_count}
              </div>
            </div>

            {activeJob.validation_report.errors.map((err) => (
              <div key={err} className="text-rose-200">
                • {err}
              </div>
            ))}
            {activeJob.validation_report.warnings.map((warn) => (
              <div key={warn} className="text-amber-200">
                • {warn}
              </div>
            ))}
          </div>

          {activeJob.status === "completed" ? (
            <>
              <div className="rounded-xl bg-[#11182B] border border-[#243356] px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                <span className="text-slate-300">
                  {activeJob.has_ground_truth_label
                    ? t.detection.labeledBanner
                    : t.detection.unlabeledBanner}
                </span>
                <div className="flex items-center gap-2">
                  <a
                    href={getReportExportDownloadUrl(`detection-${activeJob.id}`, ReportFormat.CSV)}
                    className="tm-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
                  >
                    <DownloadFileIcon className="w-3.5 h-3.5" />
                    <span>{t.common.exportCsv}</span>
                  </a>
                  <a
                    href={getReportExportDownloadUrl(`detection-${activeJob.id}`, ReportFormat.PDF)}
                    className="tm-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
                  >
                    <DownloadFileIcon className="w-3.5 h-3.5" />
                    <span>{t.common.exportPdf}</span>
                  </a>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <KpiMetricCard
                  label={t.detection.totalFlows}
                  value={formatIntegerCount(activeJob.total_flows)}
                  subtext={`${activeJob.duration_seconds}${t.common.seconds}`}
                  accent="cyan"
                />
                <KpiMetricCard
                  label={t.detection.suspiciousFlows}
                  value={formatIntegerCount(activeJob.suspicious_flows)}
                  subtext={formatPercentRatio(
                    activeJob.suspicious_flows / Math.max(activeJob.total_flows, 1),
                    1
                  )}
                  accent="rose"
                />
                <KpiMetricCard
                  label={t.detection.normalFlows}
                  value={formatIntegerCount(activeJob.normal_flows)}
                  subtext={formatPercentRatio(
                    activeJob.normal_flows / Math.max(activeJob.total_flows, 1),
                    1
                  )}
                  accent="emerald"
                />
                <KpiMetricCard
                  label={t.detection.uncoveredFlows}
                  value={formatIntegerCount(activeJob.uncovered_flows)}
                  subtext={formatPercentRatio(
                    activeJob.uncovered_flows / Math.max(activeJob.total_flows, 1),
                    1
                  )}
                  accent="amber"
                />
              </div>

              {activeJob.has_ground_truth_label && activeJob.labeled_metrics ? (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="tm-panel p-3.5 text-xs">
                    <div className="text-slate-400">Benchmark Accuracy</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-emerald-300">
                      {formatPercentRatio(activeJob.labeled_metrics.accuracy, 1)}
                    </div>
                  </div>
                  <div className="tm-panel p-3.5 text-xs">
                    <div className="text-slate-400">Benchmark Precision</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-sky-300">
                      {formatPercentRatio(activeJob.labeled_metrics.precision, 1)}
                    </div>
                  </div>
                  <div className="tm-panel p-3.5 text-xs">
                    <div className="text-slate-400">Benchmark Recall</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-indigo-300">
                      {formatPercentRatio(activeJob.labeled_metrics.recall, 1)}
                    </div>
                  </div>
                  <div className="tm-panel p-3.5 text-xs">
                    <div className="text-slate-400">Benchmark F1</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-violet-300">
                      {formatPercentRatio(activeJob.labeled_metrics.f1_score, 1)}
                    </div>
                  </div>
                </div>
              ) : null}

              <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-7 tm-panel p-5 overflow-x-auto">
                  <div className="text-sm font-semibold text-slate-100 mb-3.5">
                    {t.detection.triggeredRulesTitle}
                  </div>
                  {activeJob.triggered_rules_summary.length === 0 ? (
                    <div className="py-10 text-center text-sm text-slate-400">{t.common.noData}</div>
                  ) : (
                    <table className="w-full min-w-[500px] text-xs">
                      <thead>
                        <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                          <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Rule</th>
                          <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">{t.mining.ruleTarget}</th>
                          <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Conf / Lift</th>
                          <th className="pb-2.5 font-medium text-right whitespace-nowrap">Matched</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#1A2540]">
                        {activeJob.triggered_rules_summary.slice(0, 10).map((r) => (
                          <tr
                            key={r.rule_code}
                            onClick={() => {
                              setRuleCodeFilter((prev) => (prev === r.rule_code ? "" : r.rule_code));
                              setPage(1);
                            }}
                            className={`cursor-pointer hover:bg-slate-800/35 ${
                              ruleCodeFilter === r.rule_code ? "bg-indigo-500/15" : ""
                            }`}
                          >
                            <td className="py-2.5 pr-3 tm-mono font-semibold text-indigo-300 whitespace-nowrap">
                              {r.rule_code}
                            </td>
                            <td className="py-2.5 pr-3 whitespace-nowrap">
                              <span
                                className={`inline-flex items-center whitespace-nowrap px-2 py-0.5 rounded border text-[11px] font-medium ${getTrafficBadgeClass(
                                  r.consequent_label
                                )}`}
                              >
                                {r.consequent_label}
                              </span>
                            </td>
                            <td className="py-2.5 pr-3 tm-mono text-slate-300 whitespace-nowrap">
                              {formatPercentRatio(r.confidence, 1)} · {r.lift.toFixed(2)}x
                            </td>
                            <td className="py-2.5 text-right tm-mono text-white font-semibold whitespace-nowrap">
                              {formatIntegerCount(r.matched_records)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>

                <div className="xl:col-span-5 tm-panel p-5">
                  <div className="text-sm font-semibold text-slate-100 mb-3.5">
                    {t.mining.filterAttackType}
                  </div>
                  {attackChartData.length === 0 ? (
                    <div className="h-[240px] flex items-center justify-center text-sm text-slate-400">
                      {t.common.noData}
                    </div>
                  ) : (
                    <div className="h-[240px]">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart
                          data={attackChartData}
                          layout="vertical"
                          margin={{ top: 4, right: 16, left: 16, bottom: 4 }}
                        >
                          <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" horizontal={false} />
                          <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                          <YAxis
                            type="category"
                            dataKey="label"
                            width={118}
                            tick={{ fill: "#CBD5E1", fontSize: 11 }}
                          />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#0F172A",
                              border: "1px solid #253559",
                              borderRadius: "10px",
                              fontSize: "12px",
                            }}
                          />
                          <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                            {attackChartData.map((entry, idx) => (
                              <Cell
                                key={entry.label}
                                fill={TRAFFIC_CHART_PALETTE[idx % TRAFFIC_CHART_PALETTE.length]}
                              />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>
              </div>

              <div className="tm-panel p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="text-sm font-semibold text-slate-100">
                    {t.detection.flowTableTitle} ({formatIntegerCount(flowsData?.total ?? 0)})
                  </div>
                  <div className="flex flex-wrap items-center gap-2.5 w-full lg:w-auto">
                    <div className="relative flex-1 sm:flex-initial">
                      <SearchFieldIcon className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => {
                          setSearchQuery(e.target.value);
                          setPage(1);
                        }}
                        placeholder={t.common.search}
                        className="tm-input pl-8 pr-3 py-1.5 text-xs w-full sm:w-48"
                      />
                    </div>
                    <select
                      value={verdictFilter}
                      onChange={(e) => {
                        setVerdictFilter(e.target.value);
                        setPage(1);
                      }}
                      className="tm-input px-3 py-1.5 text-xs w-full sm:w-auto"
                    >
                      <option value="">{t.detection.verdictFilter}: {t.common.all}</option>
                      <option value={DetectionVerdict.PREDICTED_ATTACK}>
                        {t.evaluation.verdictAttack}
                      </option>
                      <option value={DetectionVerdict.NO_ALERT}>
                        {t.evaluation.verdictNoAlert}
                      </option>
                      <option value={DetectionVerdict.UNCOVERED}>
                        {t.evaluation.verdictUncovered}
                      </option>
                    </select>
                    <select
                      value={attackFilter}
                      onChange={(e) => {
                        setAttackFilter(e.target.value);
                        setPage(1);
                      }}
                      className="tm-input px-3 py-1.5 text-xs w-full sm:w-auto"
                    >
                      <option value="">{t.mining.filterAttackType}: {t.common.all}</option>
                      {(flowsData?.available_labels ?? []).map((lbl) => (
                        <option key={lbl} value={lbl}>
                          {lbl}
                        </option>
                      ))}
                    </select>
                    {ruleCodeFilter ? (
                      <button
                        type="button"
                        onClick={() => setRuleCodeFilter("")}
                        className="px-2.5 py-1.5 rounded-lg bg-indigo-500/20 border border-indigo-400/40 text-xs text-indigo-200 whitespace-nowrap cursor-pointer"
                      >
                        {ruleCodeFilter} ×
                      </button>
                    ) : null}
                  </div>
                </div>

                {!flowsData || flowsData.flows.length === 0 ? (
                  <div className="py-10 text-center text-sm text-slate-400">{t.common.noData}</div>
                ) : (
                  <>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[740px] text-xs">
                        <thead>
                          <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">#</th>
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Source → Destination</th>
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Protocol</th>
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">{t.mining.ruleTarget}</th>
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Rule</th>
                            <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Conf / Lift</th>
                            <th className="pb-2.5 font-medium text-right whitespace-nowrap">{t.common.actions}</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#1A2540]">
                          {flowsData.flows.map((flow) => (
                            <tr key={flow.id} className="hover:bg-slate-800/35">
                              <td className="py-2.5 pr-3 tm-mono text-slate-400 whitespace-nowrap">{flow.row_index}</td>
                              <td className="py-2.5 pr-3 tm-mono text-slate-200 max-w-[230px] truncate">
                                {flow.src_ip && flow.dst_ip
                                  ? `${flow.src_ip} → ${flow.dst_ip}`
                                  : flow.flow_identifier}
                              </td>
                              <td className="py-2.5 pr-3 text-slate-300 whitespace-nowrap">{flow.protocol || "—"}</td>
                              <td className="py-2.5 pr-3 whitespace-nowrap">
                                <span
                                  className={`inline-flex items-center whitespace-nowrap px-2 py-0.5 rounded border text-[11px] font-semibold ${getTrafficBadgeClass(
                                    flow.predicted_label
                                  )}`}
                                >
                                  {flow.predicted_label}
                                </span>
                              </td>
                              <td className="py-2.5 pr-3 tm-mono whitespace-nowrap">
                                {flow.matched_rule_code === "ML-FALLBACK" ? (
                                  <span className="inline-flex items-center px-2 py-0.5 rounded bg-sky-500/15 border border-sky-400/35 text-[11px] font-semibold text-sky-300">
                                    ML-FALLBACK
                                  </span>
                                ) : (
                                  <span className="text-indigo-300">
                                    {flow.matched_rule_code || "—"}
                                  </span>
                                )}
                              </td>
                              <td className="py-2.5 pr-3 tm-mono text-slate-300 whitespace-nowrap">
                                {flow.matched_rule_confidence !== null &&
                                flow.matched_rule_lift !== null
                                  ? `${formatPercentRatio(flow.matched_rule_confidence, 1)} · ${flow.matched_rule_lift.toFixed(2)}x`
                                  : "—"}
                              </td>
                              <td className="py-2.5 text-right whitespace-nowrap">
                                <button
                                  type="button"
                                  onClick={() => setInspectedFlow(flow)}
                                  className="tm-btn-secondary px-2.5 py-1 inline-flex items-center gap-1 whitespace-nowrap cursor-pointer"
                                >
                                  <InspectEyeIcon className="w-3.5 h-3.5 shrink-0" />
                                  <span>{t.common.details}</span>
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <div className="flex items-center justify-between pt-1 text-xs text-slate-400">
                      <span>
                        {t.common.page} {page} / {totalPages}
                      </span>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={page <= 1}
                          onClick={() => setPage((p) => Math.max(1, p - 1))}
                          className="tm-btn-secondary px-3 py-1.5 text-xs cursor-pointer"
                        >
                          {t.common.prev}
                        </button>
                        <button
                          type="button"
                          disabled={page >= totalPages}
                          onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                          className="tm-btn-secondary px-3 py-1.5 text-xs cursor-pointer"
                        >
                          {t.common.next}
                        </button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            </>
          ) : null}
        </>
      )}

      <FlowForensicModal flow={inspectedFlow} onClose={() => setInspectedFlow(null)} />
    </div>
  );
}
