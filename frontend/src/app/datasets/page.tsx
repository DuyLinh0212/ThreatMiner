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
  getAvailableDatasets,
  getDatasetStatsById,
  triggerDatasetReprofile,
} from "@/lib/apiClient";
import {
  formatFileSize,
  formatIntegerCount,
  isBenignTrafficLabel,
  TRAFFIC_CHART_PALETTE,
} from "@/lib/formatters";
import { DatasetStatsResponse, DatasetSummary } from "@/types/threatminer";
import { EmptyStatePanel, KpiMetricCard } from "@/components/common/UiPrimitives";
import {
  AlertBeaconIcon,
  ArrowRightFlowIcon,
  DatasetNavIcon,
  LayersStackIcon,
  SearchFieldIcon,
  VerifiedCheckIcon,
} from "@/components/icons/ThreatIcons";

export default function DatasetsPage() {
  const { t } = useLanguage();
  const [datasets, setDatasets] = useState<DatasetSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [stats, setStats] = useState<DatasetStatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [reprofiling, setReprofiling] = useState(false);

  const [featureSearch, setFeatureSearch] = useState("");
  const [numericOnly, setNumericOnly] = useState(false);
  const [recommendedOnly, setRecommendedOnly] = useState(false);
  const [activeHistogram, setActiveHistogram] = useState<string>("duration");

  const loadDatasetList = useCallback(async () => {
    setLoading(true);
    try {
      const list = await getAvailableDatasets();
      setDatasets(list);
      if (list.length > 0 && selectedId === null) {
        setSelectedId(list[0].id);
      }
    } finally {
      setLoading(false);
    }
  }, [selectedId]);

  const loadSelectedDatasetStats = useCallback(async () => {
    if (selectedId === null) return;
    const data = await getDatasetStatsById(selectedId, {
      featureSearch: featureSearch || undefined,
      numericOnly,
      recommendedOnly,
    });
    setStats(data);
    if (
      data.feature_histograms.length > 0 &&
      !data.feature_histograms.some((h) => h.feature === activeHistogram)
    ) {
      setActiveHistogram(data.feature_histograms[0].feature);
    }
  }, [selectedId, featureSearch, numericOnly, recommendedOnly, activeHistogram]);

  useEffect(() => {
    void loadDatasetList();
  }, [loadDatasetList]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadSelectedDatasetStats();
    }, 200);
    return () => window.clearTimeout(timer);
  }, [loadSelectedDatasetStats]);

  const handleReprofileDataset = async () => {
    setReprofiling(true);
    try {
      const updated = await triggerDatasetReprofile();
      await loadDatasetList();
      setSelectedId(updated.id);
      await loadSelectedDatasetStats();
    } finally {
      setReprofiling(false);
    }
  };

  if (loading && datasets.length === 0) {
    return <div className="tm-panel p-12 text-center text-sm text-slate-400">{t.common.loading}</div>;
  }

  if (!loading && datasets.length === 0) {
    return <EmptyStatePanel message={t.common.noData} />;
  }

  const currentHistogram =
    stats?.feature_histograms.find((h) => h.feature === activeHistogram) ??
    stats?.feature_histograms[0];

  const pipelineSteps = [
    t.datasets.stepParquet,
    t.datasets.stepClean,
    t.datasets.stepSplit,
    t.datasets.stepFit,
    t.datasets.stepTransform,
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
          <label className="text-xs font-medium text-slate-400 whitespace-nowrap">{t.datasets.selectDataset}</label>
          <select
            value={selectedId ?? ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="tm-input px-3.5 py-2 text-xs font-medium w-full sm:w-auto sm:min-w-[240px]"
          >
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.name} ({formatIntegerCount(ds.total_records)} {t.common.records})
              </option>
            ))}
          </select>
          {stats ? (
            <span className="px-2.5 py-1.5 rounded-lg bg-[#11182B] border border-[#1E2B48] text-[11px] text-slate-300 tm-mono">
              {stats.dataset.raw_shard_count} shards · {formatFileSize(stats.dataset.file_size_bytes)}
            </span>
          ) : null}
        </div>

        <button
          type="button"
          disabled={reprofiling}
          onClick={() => void handleReprofileDataset()}
          className="tm-btn-secondary px-3.5 py-2 text-xs cursor-pointer"
        >
          {reprofiling ? t.common.loading : t.datasets.reprofile}
        </button>
      </div>

      {stats ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <KpiMetricCard
              label={t.datasets.totalRecords}
              value={formatIntegerCount(stats.dataset.total_records)}
              subtext={`${stats.dataset.class_count} traffic classes`}
              accent="cyan"
              icon={<DatasetNavIcon className="w-4 h-4" />}
            />
            <KpiMetricCard
              label={t.datasets.totalFeatures}
              value={String(stats.dataset.total_features)}
              subtext={`${stats.recommended_features.length} ${t.datasets.recommendedOnly.toLowerCase()}`}
              accent="indigo"
              icon={<LayersStackIcon className="w-4 h-4" />}
            />
            <KpiMetricCard
              label={t.datasets.missingRatio}
              value={`${stats.dataset.missing_cell_ratio.toFixed(3)}%`}
              accent="emerald"
              icon={<VerifiedCheckIcon className="w-4 h-4" />}
            />
            <KpiMetricCard
              label={t.datasets.corruptRatio}
              value={`${stats.dataset.corrupt_value_ratio.toFixed(3)}%`}
              accent="amber"
              icon={<AlertBeaconIcon className="w-4 h-4" />}
            />
          </div>

          <div className="tm-panel p-4">
            <div className="text-xs font-semibold text-slate-300 mb-3">{t.datasets.pipelineTitle}</div>
            <div className="flex flex-wrap items-center gap-2">
              {pipelineSteps.map((step, index) => (
                <React.Fragment key={step}>
                  <div className="px-3 py-2 rounded-xl bg-[#0D1426] border border-indigo-500/30 text-xs text-slate-200 flex items-center gap-2">
                    <span className="w-5 h-5 rounded-md bg-indigo-500/20 text-indigo-300 tm-mono text-[11px] font-bold flex items-center justify-center">
                      {index + 1}
                    </span>
                    <span>{step}</span>
                  </div>
                  {index < pipelineSteps.length - 1 ? (
                    <ArrowRightFlowIcon className="w-4 h-4 text-slate-500 shrink-0" />
                  ) : null}
                </React.Fragment>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-6 tm-panel p-5">
              <div className="text-sm font-semibold text-slate-100 mb-4">
                {t.datasets.topTrafficTypes}
              </div>
              <div className="h-[290px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={stats.top_traffic_types}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 20, bottom: 4 }}
                  >
                    <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                    <YAxis
                      type="category"
                      dataKey="label"
                      width={125}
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
                      {stats.top_traffic_types.map((entry, idx) => (
                        <Cell
                          key={entry.label}
                          fill={
                            isBenignTrafficLabel(entry.label)
                              ? "#10B981"
                              : TRAFFIC_CHART_PALETTE[idx % TRAFFIC_CHART_PALETTE.length]
                          }
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="xl:col-span-6 tm-panel p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div className="text-sm font-semibold text-slate-100">
                  {t.datasets.featureDistribution}
                </div>
                <select
                  value={activeHistogram}
                  onChange={(e) => setActiveHistogram(e.target.value)}
                  className="tm-input px-3 py-1.5 text-xs"
                >
                  {stats.feature_histograms.map((hist) => (
                    <option key={hist.feature} value={hist.feature}>
                      {hist.display_name} {hist.unit ? `(${hist.unit})` : ""}
                    </option>
                  ))}
                </select>
              </div>
              {currentHistogram ? (
                <div className="h-[290px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={currentHistogram.bins}
                      margin={{ top: 8, right: 12, left: -10, bottom: 26 }}
                    >
                      <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" vertical={false} />
                      <XAxis
                        dataKey="label"
                        angle={-24}
                        textAnchor="end"
                        height={54}
                        tick={{ fill: "#94A3B8", fontSize: 10 }}
                      />
                      <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0F172A",
                          border: "1px solid #253559",
                          borderRadius: "10px",
                          fontSize: "12px",
                        }}
                      />
                      <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-[290px] flex items-center justify-center text-sm text-slate-400">
                  {t.common.noData}
                </div>
              )}
            </div>
          </div>

          <div className="tm-panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div className="text-sm font-semibold text-slate-100">
                {t.datasets.featureStatsTable} ({stats.feature_statistics.length})
              </div>
              <div className="flex flex-wrap items-center gap-2.5">
                <div className="relative">
                  <SearchFieldIcon className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={featureSearch}
                    onChange={(e) => setFeatureSearch(e.target.value)}
                    placeholder={t.common.search}
                    className="tm-input pl-8 pr-3 py-1.5 text-xs w-52"
                  />
                </div>
                <label className="inline-flex items-center gap-1.5 text-xs text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={numericOnly}
                    onChange={(e) => setNumericOnly(e.target.checked)}
                    className="accent-indigo-500"
                  />
                  <span>{t.datasets.numericOnly}</span>
                </label>
                <label className="inline-flex items-center gap-1.5 text-xs text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={recommendedOnly}
                    onChange={(e) => setRecommendedOnly(e.target.checked)}
                    className="accent-indigo-500"
                  />
                  <span>{t.datasets.recommendedOnly}</span>
                </label>
              </div>
            </div>

            {stats.feature_statistics.length === 0 ? (
              <div className="py-10 text-center text-sm text-slate-400">{t.common.noData}</div>
            ) : (
              <div className="overflow-x-auto max-h-[420px]">
                <table className="w-full min-w-[680px] text-xs">
                  <thead className="sticky top-0 bg-[#11182B] z-10">
                    <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colFeature}</th>
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colType}</th>
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colMissing}</th>
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colInfinite}</th>
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colMinMax}</th>
                      <th className="py-2.5 pr-3 font-medium">{t.datasets.colMeanMedian}</th>
                      <th className="py-2.5 font-medium text-right">{t.datasets.colDistinct}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1A2540]">
                    {stats.feature_statistics.map((feat) => (
                      <tr key={feat.name} className="hover:bg-slate-800/35">
                        <td className="py-2.5 pr-3">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-slate-200">{feat.display_name}</span>
                            {feat.is_recommended ? (
                              <span className="px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-[10px] font-semibold">
                                ★
                              </span>
                            ) : null}
                          </div>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-400">
                          {feat.is_numeric ? "Numeric" : "Categorical"}
                        </td>
                        <td className="py-2.5 pr-3 tm-mono text-slate-300">
                          {feat.missing_ratio.toFixed(2)}%
                        </td>
                        <td className="py-2.5 pr-3 tm-mono text-slate-300">
                          {formatIntegerCount(feat.infinite_count)}
                        </td>
                        <td className="py-2.5 pr-3 tm-mono text-slate-300">
                          {feat.min_value !== null && feat.max_value !== null
                            ? `${feat.min_value} / ${feat.max_value}`
                            : "—"}
                        </td>
                        <td className="py-2.5 pr-3 tm-mono text-slate-300">
                          {feat.mean_value !== null && feat.median_value !== null
                            ? `${feat.mean_value} / ${feat.median_value}`
                            : "—"}
                        </td>
                        <td className="py-2.5 text-right tm-mono text-sky-300">
                          {formatIntegerCount(feat.distinct_count)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : null}
    </div>
  );
}
