"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import { getDashboardOverview } from "@/lib/apiClient";
import {
  formatIntegerCount,
  formatIsoTimestamp,
  isBenignTrafficLabel,
  TRAFFIC_CHART_PALETTE,
} from "@/lib/formatters";
import { OverviewData } from "@/types/threatminer";
import { EmptyStatePanel, KpiMetricCard } from "@/components/common/UiPrimitives";
import {
  AlertBeaconIcon,
  ArrowRightFlowIcon,
  DatasetNavIcon,
  LayersStackIcon,
  MiningNavIcon,
  PlaySparkIcon,
  UploadCloudIcon,
} from "@/components/icons/ThreatIcons";

export default function OverviewPage() {
  const { t } = useLanguage();
  const [overview, setOverview] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadOverviewTelemetry = useCallback(async () => {
    setLoading(true);
    setErrorMessage(null);
    try {
      const data = await getDashboardOverview();
      setOverview(data);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : t.common.noData);
    } finally {
      setLoading(false);
    }
  }, [t.common.noData]);

  useEffect(() => {
    void loadOverviewTelemetry();
  }, [loadOverviewTelemetry]);

  if (loading && !overview) {
    return (
      <div className="tm-panel p-12 text-center text-sm text-slate-400">
        {t.common.loading}
      </div>
    );
  }

  if (errorMessage && !overview) {
    return (
      <EmptyStatePanel
        message={errorMessage}
        action={
          <button
            type="button"
            onClick={() => void loadOverviewTelemetry()}
            className="tm-btn-secondary px-4 py-2 text-xs cursor-pointer"
          >
            {t.common.refresh}
          </button>
        }
      />
    );
  }

  const classes = overview?.attack_distribution ?? [];
  const topPieClasses =
    classes.length <= 7
      ? classes
      : [
          ...classes.slice(0, 6),
          {
            label: "Others",
            count: classes.slice(6).reduce((acc, item) => acc + item.count, 0),
            percentage: Number(
              classes
                .slice(6)
                .reduce((acc, item) => acc + item.percentage, 0)
                .toFixed(2)
            ),
            is_benign: false,
          },
        ];
  const perfTrend = overview?.model_performance_trend ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {overview?.latest_model ? (
            <span className="px-3 py-1.5 rounded-lg bg-indigo-500/15 border border-indigo-400/30 text-indigo-200 font-medium">
              {t.overview.latestModel}: {overview.latest_model.name} ({overview.latest_model.version})
            </span>
          ) : null}
          {overview?.latest_evaluation ? (
            <span className="px-3 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-400/30 text-emerald-200 tm-mono">
              {t.overview.latestEval}: F1 {(overview.latest_evaluation.f1_score * 100).toFixed(1)}% · Coverage{" "}
              {(overview.latest_evaluation.coverage * 100).toFixed(1)}%
            </span>
          ) : null}
        </div>

        <div className="flex items-center gap-2.5">
          <Link href="/mining" className="tm-btn-primary px-3.5 py-2 text-xs inline-flex items-center gap-2">
            <PlaySparkIcon className="w-3.5 h-3.5" />
            <span>{t.overview.runNewMining}</span>
          </Link>
          <Link href="/detection" className="tm-btn-secondary px-3.5 py-2 text-xs inline-flex items-center gap-2">
            <UploadCloudIcon className="w-4 h-4" />
            <span>{t.overview.uploadCsvNow}</span>
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiMetricCard
          label={t.overview.totalRecords}
          value={formatIntegerCount(overview?.total_records ?? 0)}
          subtext={`${overview?.total_features ?? 0} ${t.common.features}`}
          accent="cyan"
          icon={<DatasetNavIcon className="w-4 h-4" />}
        />
        <KpiMetricCard
          label={t.overview.totalRules}
          value={formatIntegerCount(overview?.total_rules ?? 0)}
          subtext={`${overview?.total_models ?? 0} Mining Models`}
          accent="indigo"
          icon={<MiningNavIcon className="w-4 h-4" />}
        />
        <KpiMetricCard
          label={t.overview.miningRuns}
          value={formatIntegerCount(overview?.total_mining_runs ?? 0)}
          subtext={`${overview?.total_evaluations ?? 0} Test Evaluations`}
          accent="emerald"
          icon={<LayersStackIcon className="w-4 h-4" />}
        />
        <KpiMetricCard
          label={t.overview.suspiciousFlows}
          value={formatIntegerCount(overview?.total_suspicious_flows ?? 0)}
          subtext={`${overview?.total_upload_jobs ?? 0} CSV Runs`}
          accent="rose"
          icon={<AlertBeaconIcon className="w-4 h-4" />}
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 tm-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="text-sm font-semibold text-slate-100">{t.overview.modelTrend}</div>
            <Link
              href="/evaluation"
              className="text-xs text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1"
            >
              <span>{t.common.details}</span>
              <ArrowRightFlowIcon className="w-3.5 h-3.5" />
            </Link>
          </div>
          {perfTrend.length === 0 ? (
            <div className="h-[265px] flex items-center justify-center text-sm text-slate-400">
              {t.common.noData}
            </div>
          ) : (
            <div className="h-[265px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={perfTrend} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                  <defs>
                    <linearGradient id="f1Fill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366F1" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#6366F1" stopOpacity={0.02} />
                    </linearGradient>
                    <linearGradient id="covFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10B981" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#10B981" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="model_name"
                    padding={{ left: 28, right: 28 }}
                    tick={{ fill: "#94A3B8", fontSize: 11 }}
                  />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0F172A",
                      border: "1px solid #253559",
                      borderRadius: "10px",
                      fontSize: "12px",
                    }}
                  />
                  <Area type="monotone" dataKey="f1_score" name="F1-Score (%)" stroke="#6366F1" fill="url(#f1Fill)" strokeWidth={2.2} />
                  <Area type="monotone" dataKey="accuracy" name="Accuracy (%)" stroke="#38BDF8" fill="transparent" strokeWidth={2} />
                  <Area type="monotone" dataKey="coverage" name="Coverage (%)" stroke="#10B981" fill="url(#covFill)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="xl:col-span-5 tm-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="text-sm font-semibold text-slate-100">{t.overview.trafficDistribution}</div>
            <Link
              href="/datasets"
              className="text-xs text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1"
            >
              <span>{t.common.details}</span>
              <ArrowRightFlowIcon className="w-3.5 h-3.5" />
            </Link>
          </div>
          {topPieClasses.length === 0 ? (
            <div className="h-[265px] flex items-center justify-center text-sm text-slate-400">
              {t.common.noData}
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-3">
              <div className="h-[245px]">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={topPieClasses}
                      dataKey="count"
                      nameKey="label"
                      innerRadius={56}
                      outerRadius={88}
                      paddingAngle={2}
                      stroke="none"
                    >
                      {topPieClasses.map((entry, idx) => (
                        <Cell
                          key={entry.label}
                          fill={
                            isBenignTrafficLabel(entry.label)
                              ? "#10B981"
                              : TRAFFIC_CHART_PALETTE[idx % TRAFFIC_CHART_PALETTE.length]
                          }
                        />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0F172A",
                        border: "1px solid #253559",
                        borderRadius: "10px",
                        fontSize: "12px",
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2 max-h-[245px] overflow-y-auto pr-1">
                {topPieClasses.map((entry, idx) => (
                  <div key={entry.label} className="flex items-center justify-between text-xs gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{
                          backgroundColor: isBenignTrafficLabel(entry.label)
                            ? "#10B981"
                            : TRAFFIC_CHART_PALETTE[idx % TRAFFIC_CHART_PALETTE.length],
                        }}
                      />
                      <span className="text-slate-300 truncate">{entry.label}</span>
                    </div>
                    <span className="tm-mono text-slate-400 shrink-0">{entry.percentage}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="tm-panel p-5">
          <div className="flex items-center justify-between mb-3.5">
            <div className="text-sm font-semibold text-slate-100">{t.overview.recentMining}</div>
            <Link href="/mining" className="text-xs text-indigo-400 hover:text-indigo-300">
              {t.common.details}
            </Link>
          </div>
          {!overview?.recent_mining_jobs.length ? (
            <div className="py-10 text-center text-sm text-slate-400">{t.common.noData}</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[460px] text-xs">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                    <th className="pb-2.5 font-medium">{t.mining.modelName}</th>
                    <th className="pb-2.5 font-medium">{t.mining.ruleCount}</th>
                    <th className="pb-2.5 font-medium">Runtime</th>
                    <th className="pb-2.5 font-medium text-right">{t.reports.colCreatedAt}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1A2540]">
                  {overview.recent_mining_jobs.map((job) => (
                    <tr key={job.id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 pr-3 font-medium text-slate-200">{job.model_name}</td>
                      <td className="py-2.5 pr-3 tm-mono text-indigo-300">{job.rule_count}</td>
                      <td className="py-2.5 pr-3 tm-mono text-slate-400">
                        {job.duration_seconds} {t.common.seconds}
                      </td>
                      <td className="py-2.5 text-right text-slate-400">
                        {formatIsoTimestamp(job.started_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="tm-panel p-5">
          <div className="flex items-center justify-between mb-3.5">
            <div className="text-sm font-semibold text-slate-100">{t.overview.recentDetections}</div>
            <Link href="/detection" className="text-xs text-indigo-400 hover:text-indigo-300">
              {t.common.details}
            </Link>
          </div>
          {!overview?.recent_detections.length ? (
            <div className="py-10 text-center text-sm text-slate-400">{t.common.noData}</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[460px] text-xs">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                    <th className="pb-2.5 font-medium">CSV</th>
                    <th className="pb-2.5 font-medium">{t.detection.totalFlows}</th>
                    <th className="pb-2.5 font-medium">{t.detection.suspiciousFlows}</th>
                    <th className="pb-2.5 font-medium text-right">{t.detection.uncoveredFlows}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1A2540]">
                  {overview.recent_detections.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 pr-3 font-medium text-slate-200 max-w-[200px] truncate">
                        {item.filename}
                      </td>
                      <td className="py-2.5 pr-3 tm-mono text-slate-300">
                        {formatIntegerCount(item.total_flows)}
                      </td>
                      <td className="py-2.5 pr-3 tm-mono text-rose-400 font-semibold">
                        {formatIntegerCount(item.suspicious_flows)}
                      </td>
                      <td className="py-2.5 text-right tm-mono text-amber-300">
                        {formatIntegerCount(item.uncovered_flows)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
