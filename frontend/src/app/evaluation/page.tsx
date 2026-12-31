"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import {
  getEvaluationHistory,
  getReportExportDownloadUrl,
  getSavedMiningModels,
  runModelEvaluationOnTest,
} from "@/lib/apiClient";
import {
  formatIntegerCount,
  formatPercentRatio,
  getTrafficBadgeClass,
} from "@/lib/formatters";
import {
  ConflictResolutionStrategy,
  EvaluationItem,
  MiningModelSummary,
  ReportFormat,
} from "@/types/threatminer";
import { EmptyStatePanel, KpiMetricCard } from "@/components/common/UiPrimitives";
import { ConfusionMatrixHeatmap } from "@/components/evaluation/ConfusionMatrixHeatmap";
import { KFoldValidationPanel } from "@/components/evaluation/KFoldValidationPanel";
import {
  DownloadFileIcon,
  EvaluationNavIcon,
  PlaySparkIcon,
} from "@/components/icons/ThreatIcons";

export default function EvaluationPage() {
  const { t } = useLanguage();
  const [models, setModels] = useState<MiningModelSummary[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationItem[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<number | null>(null);
  const [activeEvalId, setActiveEvalId] = useState<number | null>(null);
  const [strategy, setStrategy] = useState<ConflictResolutionStrategy>(
    ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING
  );
  const [includeBaselines, setIncludeBaselines] = useState<boolean>(true);
  const [enableMlFallback, setEnableMlFallback] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [running, setRunning] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadEvaluationWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [modelList, evalList] = await Promise.all([
        getSavedMiningModels(),
        getEvaluationHistory(),
      ]);
      setModels(modelList);
      setEvaluations(evalList);
      if (modelList.length > 0 && selectedModelId === null) {
        setSelectedModelId(modelList[0].id);
      }
      if (evalList.length > 0 && activeEvalId === null) {
        setActiveEvalId(evalList[0].id);
      }
    } finally {
      setLoading(false);
    }
  }, [selectedModelId, activeEvalId]);

  useEffect(() => {
    void loadEvaluationWorkspace();
  }, [loadEvaluationWorkspace]);

  const handleRunEvaluation = async () => {
    if (selectedModelId === null) return;
    setRunning(true);
    setErrorMsg(null);
    try {
      const created = await runModelEvaluationOnTest({
        mining_model_id: selectedModelId,
        conflict_strategy: strategy,
        include_baselines: includeBaselines,
        enable_ml_fallback: enableMlFallback,
      });
      const refreshed = await getEvaluationHistory();
      setEvaluations(refreshed);
      setActiveEvalId(created.id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Evaluation failed");
    } finally {
      setRunning(false);
    }
  };

  if (loading && evaluations.length === 0 && models.length === 0) {
    return <div className="tm-panel p-12 text-center text-sm text-slate-400">{t.common.loading}</div>;
  }

  const activeEval =
    evaluations.find((item) => item.id === activeEvalId) ?? evaluations[0] ?? null;

  const summaryBarData = activeEval
    ? [
        { metric: "Attack F1", value: Number((activeEval.f1_score * 100).toFixed(1)), color: "#8B5CF6" },
        { metric: "Macro-F1", value: Number((activeEval.macro_f1 * 100).toFixed(1)), color: "#A855F7" },
        { metric: "Recall", value: Number((activeEval.recall * 100).toFixed(1)), color: "#F59E0B" },
        { metric: "Precision", value: Number((activeEval.precision * 100).toFixed(1)), color: "#3B82F6" },
        { metric: "Accuracy", value: Number((activeEval.accuracy * 100).toFixed(1)), color: "#10B981" },
        { metric: "Coverage", value: Number((activeEval.coverage * 100).toFixed(1)), color: "#38BDF8" },
      ]
    : [];

  const baselineChartData = activeEval
    ? [
        {
          name: "FP-Growth Rules",
          accuracy: Number((activeEval.accuracy * 100).toFixed(1)),
          f1: Number((activeEval.f1_score * 100).toFixed(1)),
          macroF1: Number((activeEval.macro_f1 * 100).toFixed(1)),
          fpr: Number((activeEval.false_positive_rate * 100).toFixed(2)),
          coverage: Number((activeEval.coverage * 100).toFixed(1)),
        },
        ...activeEval.baseline_comparisons.map((b) => ({
          name: b.model_key === "decision_tree" ? "Decision Tree" : "Random Forest",
          accuracy: Number((b.accuracy * 100).toFixed(1)),
          f1: Number((b.f1_score * 100).toFixed(1)),
          macroF1: Number((b.macro_f1 * 100).toFixed(1)),
          fpr: Number((b.false_positive_rate * 100).toFixed(2)),
          coverage: Number((b.coverage * 100).toFixed(1)),
        })),
      ]
    : [];

  return (
    <div className="space-y-5">
      <div className="tm-panel p-4 space-y-3.5">
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-12 gap-3 items-end">
          <div className="xl:col-span-4">
            <label className="block text-[11px] text-slate-400 mb-1">
              {t.evaluation.selectModel}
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

          <div className="xl:col-span-4">
            <label className="block text-[11px] text-slate-400 mb-1">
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

          <div className="md:col-span-2 xl:col-span-4">
            {evaluations.length > 0 ? (
              <>
                <label className="block text-[11px] text-slate-400 mb-1">
                  {t.overview.latestEval}
                </label>
                <select
                  value={activeEval?.id ?? ""}
                  onChange={(e) => setActiveEvalId(Number(e.target.value))}
                  className="tm-input w-full px-3 py-2 text-xs"
                >
                  {evaluations.map((ev) => (
                    <option key={ev.id} value={ev.id}>
                      #{ev.id} · {ev.model_name} ({(ev.f1_score * 100).toFixed(1)}% F1)
                    </option>
                  ))}
                </select>
              </>
            ) : null}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2.5 border-t border-[#1A2540]">
          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={includeBaselines}
                onChange={(e) => setIncludeBaselines(e.target.checked)}
                className="accent-indigo-500"
              />
              <span>{t.evaluation.includeBaselines}</span>
            </label>
            <label className="inline-flex items-center gap-2 text-xs text-sky-200 cursor-pointer">
              <input
                type="checkbox"
                checked={enableMlFallback}
                onChange={(e) => setEnableMlFallback(e.target.checked)}
                className="accent-sky-400"
              />
              <span>{t.evaluation.enableMlFallback}</span>
            </label>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={running || selectedModelId === null}
              onClick={() => void handleRunEvaluation()}
              className="tm-btn-primary px-4 py-2 text-xs inline-flex items-center gap-2 whitespace-nowrap cursor-pointer"
            >
              <PlaySparkIcon className="w-3.5 h-3.5 shrink-0" />
              <span>{running ? t.evaluation.runningEval : t.evaluation.runEvalBtn}</span>
            </button>

            {activeEval ? (
              <a
                href={getReportExportDownloadUrl(`evaluation-${activeEval.id}`, ReportFormat.PDF)}
                className="tm-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5 whitespace-nowrap"
              >
                <DownloadFileIcon className="w-3.5 h-3.5 shrink-0" />
                <span>{t.common.exportPdf}</span>
              </a>
            ) : null}
          </div>
        </div>
      </div>

      {errorMsg ? (
        <div className="rounded-xl bg-rose-500/15 border border-rose-500/35 px-4 py-2.5 text-xs text-rose-200">
          {errorMsg}
        </div>
      ) : null}

      {!activeEval ? (
        <EmptyStatePanel message={t.common.noData} />
      ) : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3.5">
            <KpiMetricCard
              label={t.evaluation.accuracy}
              value={formatPercentRatio(activeEval.accuracy, 1)}
              accent="emerald"
            />
            <KpiMetricCard
              label={t.evaluation.precision}
              value={formatPercentRatio(activeEval.precision, 1)}
              accent="cyan"
            />
            <KpiMetricCard
              label={t.evaluation.recall}
              value={formatPercentRatio(activeEval.recall, 1)}
              accent="indigo"
            />
            <KpiMetricCard
              label={t.evaluation.f1Score}
              value={formatPercentRatio(activeEval.f1_score, 1)}
              subtext={`Macro-F1 ${formatPercentRatio(activeEval.macro_f1, 1)}`}
              accent="indigo"
            />
            <KpiMetricCard
              label={t.evaluation.fpr}
              value={formatPercentRatio(activeEval.false_positive_rate, 2)}
              accent="rose"
            />
            <KpiMetricCard
              label={t.evaluation.coverage}
              value={formatPercentRatio(activeEval.coverage, 1)}
              subtext={`${formatIntegerCount(activeEval.uncovered_count)} uncovered`}
              accent="amber"
              icon={<EvaluationNavIcon className="w-4 h-4" />}
            />
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-7 tm-panel p-5">
              <div className="text-sm font-semibold text-slate-100 mb-3">
                {t.evaluation.confusionMatrix}
              </div>
              <ConfusionMatrixHeatmap
                actualLabels={activeEval.confusion_matrix.actual_labels ?? []}
                predictedLabels={activeEval.confusion_matrix.predicted_labels ?? []}
                matrix={activeEval.confusion_matrix.matrix ?? []}
              />
            </div>

            <div className="xl:col-span-5 tm-panel p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="text-sm font-semibold text-slate-100 mb-3">
                  {t.evaluation.verdictSplit}
                </div>
                <div className="grid grid-cols-3 gap-2.5 mb-4">
                  <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3">
                    <div className="text-[11px] text-rose-200">{t.evaluation.verdictAttack}</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-rose-300">
                      {formatIntegerCount(activeEval.verdict_breakdown.predicted_attack ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 p-3">
                    <div className="text-[11px] text-emerald-200">{t.evaluation.verdictNoAlert}</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-emerald-300">
                      {formatIntegerCount(activeEval.verdict_breakdown.no_alert ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-3">
                    <div className="text-[11px] text-amber-200">{t.evaluation.verdictUncovered}</div>
                    <div className="mt-1 text-lg font-bold tm-mono text-amber-300">
                      {formatIntegerCount(activeEval.verdict_breakdown.uncovered ?? 0)}
                    </div>
                  </div>
                </div>
                {activeEval.verdict_breakdown.hybrid_enabled ? (
                  <div className="grid grid-cols-2 gap-2.5 mb-3">
                    <div className="rounded-xl bg-indigo-500/10 border border-indigo-400/30 px-3 py-2 text-xs flex items-center justify-between">
                      <span className="text-indigo-200">{t.evaluation.hybridRuleCovered}</span>
                      <span className="tm-mono font-bold text-indigo-300">
                        {formatIntegerCount(Number(activeEval.verdict_breakdown.rule_covered ?? 0))}
                      </span>
                    </div>
                    <div className="rounded-xl bg-sky-500/10 border border-sky-400/30 px-3 py-2 text-xs flex items-center justify-between">
                      <span className="text-sky-200">{t.evaluation.hybridMlFallback}</span>
                      <span className="tm-mono font-bold text-sky-300">
                        {formatIntegerCount(Number(activeEval.verdict_breakdown.ml_fallback ?? 0))}
                      </span>
                    </div>
                  </div>
                ) : null}
              </div>

              <div className="h-[240px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={summaryBarData}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 6, bottom: 4 }}
                  >
                    <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                    <YAxis
                      type="category"
                      dataKey="metric"
                      width={86}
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
                    <Bar dataKey="value" radius={[0, 6, 6, 0]} isAnimationActive={false}>
                      {summaryBarData.map((entry) => (
                        <Cell key={entry.metric} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-6 tm-panel p-5 overflow-x-auto">
              <div className="text-sm font-semibold text-slate-100 mb-3.5">
                {t.evaluation.perClassTitle}
              </div>
              <table className="w-full min-w-[480px] text-xs">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                    <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">{t.mining.filterAttackType}</th>
                    <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Support</th>
                    <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Precision</th>
                    <th className="pb-2.5 pr-3 font-medium whitespace-nowrap">Recall</th>
                    <th className="pb-2.5 font-medium text-right whitespace-nowrap">F1-Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1A2540]">
                  {activeEval.per_class_metrics.map((row) => (
                    <tr key={row.label} className="hover:bg-slate-800/30">
                      <td className="py-2.5 pr-3 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center whitespace-nowrap px-2 py-0.5 rounded-md border font-medium ${getTrafficBadgeClass(
                            row.label
                          )}`}
                        >
                          {row.label}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 tm-mono text-slate-300">
                        {formatIntegerCount(row.support_count)}
                      </td>
                      <td className="py-2.5 pr-3 tm-mono text-sky-300">
                        {formatPercentRatio(row.precision, 1)}
                      </td>
                      <td className="py-2.5 pr-3 tm-mono text-amber-300">
                        {formatPercentRatio(row.recall, 1)}
                      </td>
                      <td className="py-2.5 text-right tm-mono text-emerald-300 font-semibold">
                        {formatPercentRatio(row.f1_score, 1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="xl:col-span-6 tm-panel p-5">
              <div className="text-sm font-semibold text-slate-100 mb-3.5">
                {t.evaluation.baselineTitle}
              </div>
              {baselineChartData.length <= 1 ? (
                <div className="py-12 text-center text-sm text-slate-400">{t.common.noData}</div>
              ) : (
                <div className="h-[270px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={baselineChartData} margin={{ top: 8, right: 16, left: -12, bottom: 8 }}>
                      <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0F172A",
                          border: "1px solid #253559",
                          borderRadius: "10px",
                          fontSize: "12px",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Bar dataKey="accuracy" name="Accuracy (%)" fill="#10B981" radius={[5, 5, 0, 0]} isAnimationActive={false} />
                      <Bar dataKey="f1" name="Attack F1 (%)" fill="#6366F1" radius={[5, 5, 0, 0]} isAnimationActive={false} />
                      <Bar dataKey="macroF1" name="Macro-F1 (%)" fill="#38BDF8" radius={[5, 5, 0, 0]} isAnimationActive={false} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
              {baselineChartData.length > 1 ? (
                <div className="mt-3 overflow-x-auto border-t border-[#1E2B48] pt-3">
                  <table className="w-full text-[11px]">
                    <thead>
                      <tr className="text-left text-slate-400">
                        <th className="pb-1.5 pr-2 font-medium">Approach</th>
                        <th className="pb-1.5 pr-2 font-medium">Accuracy</th>
                        <th className="pb-1.5 pr-2 font-medium">Attack F1</th>
                        <th className="pb-1.5 pr-2 font-medium">Macro-F1</th>
                        <th className="pb-1.5 font-medium text-right">FPR</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#1A2540]">
                      {baselineChartData.map((row) => (
                        <tr key={row.name}>
                          <td className="py-1.5 pr-2 font-medium text-slate-200">{row.name}</td>
                          <td className="py-1.5 pr-2 tm-mono text-emerald-300">{row.accuracy}%</td>
                          <td className="py-1.5 pr-2 tm-mono text-indigo-300">{row.f1}%</td>
                          <td className="py-1.5 pr-2 tm-mono text-sky-300">{row.macroF1}%</td>
                          <td className="py-1.5 text-right tm-mono text-rose-300">{row.fpr}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </div>
          </div>

          <div className="tm-panel p-5 overflow-x-auto">
            <div className="text-sm font-semibold text-slate-100 mb-3.5">
              {t.evaluation.modelComparisonTitle}
            </div>
            <table className="w-full min-w-[760px] text-xs">
              <thead>
                <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                  <th className="pb-2.5 pr-3 font-medium">Model</th>
                  <th className="pb-2.5 pr-3 font-medium">Min Supp / Conf</th>
                  <th className="pb-2.5 pr-3 font-medium">{t.mining.ruleCount}</th>
                  <th className="pb-2.5 pr-3 font-medium">Mining Time</th>
                  <th className="pb-2.5 pr-3 font-medium">Accuracy</th>
                  <th className="pb-2.5 pr-3 font-medium">Attack F1</th>
                  <th className="pb-2.5 pr-3 font-medium">Macro-F1</th>
                  <th className="pb-2.5 pr-3 font-medium">FPR</th>
                  <th className="pb-2.5 font-medium text-right">Coverage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1A2540]">
                {evaluations.map((ev) => (
                  <tr
                    key={ev.id}
                    onClick={() => setActiveEvalId(ev.id)}
                    className={`cursor-pointer hover:bg-slate-800/40 ${
                      ev.id === activeEval.id ? "bg-indigo-500/10" : ""
                    }`}
                  >
                    <td className="py-2.5 pr-3 font-semibold text-slate-100">
                      {ev.model_name}{" "}
                      <span className="tm-mono text-[11px] text-indigo-300 font-normal">
                        ({ev.model_version})
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-slate-300">
                      {formatPercentRatio(ev.min_support, 1)} / {formatPercentRatio(ev.min_confidence, 0)}
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-indigo-300">{ev.rule_count}</td>
                    <td className="py-2.5 pr-3 tm-mono text-slate-400">
                      {ev.mining_duration_seconds}
                      {t.common.seconds}
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-emerald-300">
                      {formatPercentRatio(ev.accuracy, 1)}
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-indigo-300 font-semibold">
                      {formatPercentRatio(ev.f1_score, 1)}
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-sky-300">
                      {formatPercentRatio(ev.macro_f1, 1)}
                    </td>
                    <td className="py-2.5 pr-3 tm-mono text-rose-300">
                      {formatPercentRatio(ev.false_positive_rate, 2)}
                    </td>
                    <td className="py-2.5 text-right tm-mono text-amber-300">
                      {formatPercentRatio(ev.coverage, 1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <KFoldValidationPanel
            models={models}
            selectedModelId={selectedModelId}
            strategy={strategy}
            enableMlFallback={enableMlFallback}
          />
        </>
      )}
    </div>
  );
}
