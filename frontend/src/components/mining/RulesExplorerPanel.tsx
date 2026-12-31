"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import {
  getAssociationRulesByModel,
  getModelRulesExportUrl,
} from "@/lib/apiClient";
import {
  formatIntegerCount,
  formatPercentRatio,
  formatReadableFeatureName,
  formatReadableRuleItem,
  getTrafficBadgeClass,
} from "@/lib/formatters";
import {
  AssociationRuleItem,
  AssociationRuleListResponse,
  ReportFormat,
  RuleSortField,
  SortDirection,
} from "@/types/threatminer";
import { EmptyStatePanel } from "@/components/common/UiPrimitives";
import {
  ArrowRightFlowIcon,
  CloseCrossIcon,
  DownloadFileIcon,
  InspectEyeIcon,
  SearchFieldIcon,
} from "@/components/icons/ThreatIcons";

export function RulesExplorerPanel({ modelId }: { modelId: number | null }) {
  const { t } = useLanguage();
  const [data, setData] = useState<AssociationRuleListResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const [attackLabel, setAttackLabel] = useState<string>("");
  const [feature, setFeature] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [attackOnly, setAttackOnly] = useState<boolean>(false);
  const [minSupport, setMinSupport] = useState<number>(0);
  const [minConfidence, setMinConfidence] = useState<number>(0);
  const [sortBy, setSortBy] = useState<RuleSortField>(RuleSortField.LIFT);
  const [sortOrder, setSortOrder] = useState<SortDirection>(SortDirection.DESC);
  const [page, setPage] = useState<number>(1);
  const [inspectedRule, setInspectedRule] = useState<AssociationRuleItem | null>(null);

  const fetchFilteredRules = useCallback(async () => {
    if (modelId === null) return;
    setLoading(true);
    try {
      const response = await getAssociationRulesByModel(modelId, {
        attackLabel: attackLabel || undefined,
        feature: feature || undefined,
        search: search || undefined,
        attackOnly,
        minSupport: minSupport > 0 ? minSupport : undefined,
        minConfidence: minConfidence > 0 ? minConfidence : undefined,
        sortBy,
        sortOrder,
        page,
        pageSize: 18,
      });
      setData(response);
    } finally {
      setLoading(false);
    }
  }, [modelId, attackLabel, feature, search, attackOnly, minSupport, minConfidence, sortBy, sortOrder, page]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchFilteredRules();
    }, 180);
    return () => window.clearTimeout(timer);
  }, [fetchFilteredRules]);

  if (modelId === null) {
    return <EmptyStatePanel message={t.common.noData} />;
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  const scatterPoints = (data?.rules ?? []).map((r) => ({
    code: r.rule_code,
    target: r.consequent_label,
    supportPct: Number((r.support * 100).toFixed(2)),
    confidencePct: Number((r.confidence * 100).toFixed(1)),
    lift: r.lift,
  }));

  return (
    <div className="space-y-5">
      <div className="tm-panel p-4 space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setSortBy(RuleSortField.LIFT);
                setSortOrder(SortDirection.DESC);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
                sortBy === RuleSortField.LIFT
                  ? "bg-indigo-500/20 border-indigo-400 text-indigo-100"
                  : "bg-[#0B1121] border-[#1E2B48] text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.mining.quickHighestLift}
            </button>
            <button
              type="button"
              onClick={() => {
                setSortBy(RuleSortField.ITEM_COUNT);
                setSortOrder(SortDirection.DESC);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
                sortBy === RuleSortField.ITEM_COUNT
                  ? "bg-indigo-500/20 border-indigo-400 text-indigo-100"
                  : "bg-[#0B1121] border-[#1E2B48] text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.mining.quickMostItems}
            </button>
            <button
              type="button"
              onClick={() => {
                setSortBy(RuleSortField.CONFIDENCE);
                setSortOrder(SortDirection.DESC);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
                sortBy === RuleSortField.CONFIDENCE
                  ? "bg-indigo-500/20 border-indigo-400 text-indigo-100"
                  : "bg-[#0B1121] border-[#1E2B48] text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.mining.quickHighestConf}
            </button>
          </div>

          <div className="flex items-center gap-2">
            <a
              href={getModelRulesExportUrl(modelId, ReportFormat.CSV)}
              className="tm-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
            >
              <DownloadFileIcon className="w-3.5 h-3.5" />
              <span>{t.common.exportCsv}</span>
            </a>
            <a
              href={getModelRulesExportUrl(modelId, ReportFormat.JSON)}
              className="tm-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
            >
              <DownloadFileIcon className="w-3.5 h-3.5" />
              <span>{t.common.exportJson}</span>
            </a>
            <a
              href={getModelRulesExportUrl(modelId, ReportFormat.PDF)}
              className="tm-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
            >
              <DownloadFileIcon className="w-3.5 h-3.5" />
              <span>{t.common.exportPdf}</span>
            </a>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
          <div className="relative">
            <SearchFieldIcon className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder={t.common.search}
              className="tm-input w-full pl-8 pr-3 py-2 text-xs"
            />
          </div>

          <select
            value={attackLabel}
            onChange={(e) => {
              setAttackLabel(e.target.value);
              setPage(1);
            }}
            className="tm-input px-3 py-2 text-xs"
          >
            <option value="">{t.mining.filterAttackType}: {t.common.all}</option>
            {(data?.available_labels ?? []).map((lbl) => (
              <option key={lbl} value={lbl}>
                {lbl}
              </option>
            ))}
          </select>

          <select
            value={feature}
            onChange={(e) => {
              setFeature(e.target.value);
              setPage(1);
            }}
            className="tm-input px-3 py-2 text-xs"
          >
            <option value="">{t.mining.filterFeature}: {t.common.all}</option>
            {(data?.available_features ?? []).map((feat) => (
              <option key={feat} value={feat}>
                {formatReadableFeatureName(feat)}
              </option>
            ))}
          </select>

          <div>
            <div className="flex justify-between text-[11px] text-slate-400 mb-1">
              <span>{t.mining.supportThreshold}</span>
              <span className="tm-mono text-indigo-300">{(minSupport * 100).toFixed(1)}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={0.2}
              step={0.005}
              value={minSupport}
              onChange={(e) => {
                setMinSupport(Number(e.target.value));
                setPage(1);
              }}
              className="w-full accent-indigo-500"
            />
          </div>

          <div>
            <div className="flex justify-between text-[11px] text-slate-400 mb-1">
              <span>{t.mining.confidenceThreshold}</span>
              <span className="tm-mono text-sky-300">{(minConfidence * 100).toFixed(0)}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={0.99}
              step={0.05}
              value={minConfidence}
              onChange={(e) => {
                setMinConfidence(Number(e.target.value));
                setPage(1);
              }}
              className="w-full accent-sky-400"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <label className="inline-flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={attackOnly}
              onChange={(e) => {
                setAttackOnly(e.target.checked);
                setPage(1);
              }}
              className="accent-rose-500"
            />
            <span>{t.mining.attackOnly}</span>
          </label>
          <span className="text-slate-400 tm-mono">
            {formatIntegerCount(data?.total ?? 0)} {t.common.rules}
          </span>
        </div>
      </div>

      {scatterPoints.length > 0 ? (
        <div className="tm-panel p-5">
          <div className="text-xs font-semibold text-slate-300 mb-3">{t.mining.scatterTitle}</div>
          <div className="h-[220px]">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 8, right: 16, left: -10, bottom: 4 }}>
                <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  dataKey="supportPct"
                  name="Support (%)"
                  unit="%"
                  tick={{ fill: "#94A3B8", fontSize: 11 }}
                />
                <YAxis
                  type="number"
                  dataKey="confidencePct"
                  name="Confidence (%)"
                  unit="%"
                  domain={[0, 100]}
                  tick={{ fill: "#94A3B8", fontSize: 11 }}
                />
                <ZAxis type="number" dataKey="lift" range={[45, 280]} name="Lift" />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  contentStyle={{
                    backgroundColor: "#0F172A",
                    border: "1px solid #253559",
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />
                <Scatter data={scatterPoints} fill="#7C5CFF" fillOpacity={0.78} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : null}

      {loading && !data ? (
        <div className="tm-panel p-10 text-center text-sm text-slate-400">{t.common.loading}</div>
      ) : !data || data.rules.length === 0 ? (
        <EmptyStatePanel message={t.common.noData} />
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {data.rules.map((rule) => (
              <div
                key={rule.id}
                className="tm-panel-interactive p-4 flex flex-col justify-between gap-3.5"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="tm-mono text-xs font-semibold text-indigo-300 bg-indigo-500/15 border border-indigo-500/30 px-2 py-0.5 rounded-md">
                      {rule.rule_code}
                    </span>
                    <span className="text-[11px] text-slate-400 tm-mono">
                      {rule.item_count} {t.mining.items}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setInspectedRule(rule)}
                    className="text-xs text-slate-400 hover:text-indigo-300 inline-flex items-center gap-1 cursor-pointer"
                  >
                    <InspectEyeIcon className="w-3.5 h-3.5" />
                    <span>{t.common.details}</span>
                  </button>
                </div>

                <div className="flex flex-wrap items-center gap-1.5">
                  {rule.antecedents.map((item) => {
                    const parsed = formatReadableRuleItem(item);
                    return (
                      <span
                        key={item}
                        className="px-2.5 py-1 rounded-lg bg-[#0B1224] border border-[#223254] text-xs text-slate-200"
                      >
                        <span className="text-slate-400">{parsed.feature}:</span>{" "}
                        <span className="font-semibold text-sky-300">{parsed.bucket}</span>
                      </span>
                    );
                  })}
                  <ArrowRightFlowIcon className="w-4 h-4 text-indigo-400 mx-0.5 shrink-0" />
                  <span
                    className={`px-2.5 py-1 rounded-lg border text-xs font-semibold ${getTrafficBadgeClass(
                      rule.consequent_label
                    )}`}
                  >
                    {rule.consequent_label}
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#1A2540]">
                  <div>
                    <div className="text-[11px] text-slate-400">{t.mining.support}</div>
                    <div className="text-sm font-bold text-slate-100 tm-mono">
                      {formatPercentRatio(rule.support, 2)}
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-400">{t.mining.confidence}</div>
                    <div className="text-sm font-bold text-emerald-300 tm-mono">
                      {formatPercentRatio(rule.confidence, 1)}
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-400">{t.mining.lift}</div>
                    <div className="text-sm font-bold text-indigo-300 tm-mono">
                      {rule.lift.toFixed(2)}x
                    </div>
                  </div>
                </div>
              </div>
            ))}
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

      {inspectedRule ? (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="tm-panel max-w-xl w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[#1E2B48] pb-3">
              <div className="flex items-center gap-2.5">
                <span className="tm-mono text-xs font-bold text-indigo-300 bg-indigo-500/15 px-2.5 py-1 rounded-lg">
                  {inspectedRule.rule_code}
                </span>
                <span className="text-sm font-semibold text-white">{t.mining.ruleDetailTitle}</span>
              </div>
              <button
                type="button"
                onClick={() => setInspectedRule(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <CloseCrossIcon className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-medium text-slate-400">{t.mining.rulePattern}</div>
              <div className="flex flex-wrap gap-2">
                {inspectedRule.antecedents.map((item) => {
                  const parsed = formatReadableRuleItem(item);
                  return (
                    <span
                      key={item}
                      className="px-3 py-1.5 rounded-lg bg-[#0B1224] border border-[#243459] text-xs text-slate-100"
                    >
                      {parsed.feature}: <strong className="text-sky-300">{parsed.bucket}</strong>
                    </span>
                  );
                })}
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="text-xs font-medium text-slate-400">{t.mining.ruleTarget}</div>
              <span
                className={`inline-block px-3 py-1.5 rounded-lg border text-xs font-semibold ${getTrafficBadgeClass(
                  inspectedRule.consequent_label
                )}`}
              >
                {inspectedRule.consequent_label}
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
              <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
                <div className="text-[11px] text-slate-400">{t.mining.support}</div>
                <div className="mt-1 text-base font-bold tm-mono text-white">
                  {formatPercentRatio(inspectedRule.support, 2)}
                </div>
              </div>
              <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
                <div className="text-[11px] text-slate-400">{t.mining.confidence}</div>
                <div className="mt-1 text-base font-bold tm-mono text-emerald-300">
                  {formatPercentRatio(inspectedRule.confidence, 2)}
                </div>
              </div>
              <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
                <div className="text-[11px] text-slate-400">{t.mining.lift}</div>
                <div className="mt-1 text-base font-bold tm-mono text-indigo-300">
                  {inspectedRule.lift.toFixed(3)}x
                </div>
              </div>
              <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
                <div className="text-[11px] text-slate-400">{t.mining.matchedTrain}</div>
                <div className="mt-1 text-base font-bold tm-mono text-sky-300">
                  {formatIntegerCount(inspectedRule.match_count)}
                </div>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
