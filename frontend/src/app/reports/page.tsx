"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import {
  getAnalysisReportHistory,
  getReportExportDownloadUrl,
} from "@/lib/apiClient";
import { formatIsoTimestamp } from "@/lib/formatters";
import {
  ReportEntityType,
  ReportFormat,
  ReportHistoryItem,
} from "@/types/threatminer";
import { EmptyStatePanel } from "@/components/common/UiPrimitives";
import {
  DownloadFileIcon,
  SearchFieldIcon,
} from "@/components/icons/ThreatIcons";

export default function ReportsPage() {
  const { t } = useLanguage();
  const [items, setItems] = useState<ReportHistoryItem[]>([]);
  const [entityType, setEntityType] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);

  const loadReports = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getAnalysisReportHistory({
        entityType: (entityType as ReportEntityType) || undefined,
        search: search || undefined,
      });
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }, [entityType, search]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadReports();
    }, 180);
    return () => window.clearTimeout(timer);
  }, [loadReports]);

  const categoryBadge = (type: ReportEntityType) => {
    if (type === ReportEntityType.MINING_MODEL) {
      return {
        label: t.reports.typeMining,
        cls: "bg-indigo-500/15 text-indigo-300 border-indigo-500/35",
      };
    }
    if (type === ReportEntityType.EVALUATION) {
      return {
        label: t.reports.typeEval,
        cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
      };
    }
    return {
      label: t.reports.typeDetection,
      cls: "bg-rose-500/15 text-rose-300 border-rose-500/35",
    };
  };

  return (
    <div className="space-y-5">
      <div className="tm-panel p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 w-full sm:w-auto">
          <div className="relative flex-1 sm:flex-initial">
            <SearchFieldIcon className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.common.search}
              className="tm-input pl-8 pr-3 py-2 text-xs w-full sm:w-60"
            />
          </div>

          <select
            value={entityType}
            onChange={(e) => setEntityType(e.target.value)}
            className="tm-input px-3 py-2 text-xs w-full sm:w-auto"
          >
            <option value="">{t.reports.filterType}: {t.common.all}</option>
            <option value={ReportEntityType.MINING_MODEL}>{t.reports.typeMining}</option>
            <option value={ReportEntityType.EVALUATION}>{t.reports.typeEval}</option>
            <option value={ReportEntityType.DETECTION}>{t.reports.typeDetection}</option>
          </select>
        </div>

        <span className="text-xs tm-mono text-slate-400 whitespace-nowrap">
          {items.length} {t.reports.reportsCount}
        </span>
      </div>

      {loading && items.length === 0 ? (
        <div className="tm-panel p-12 text-center text-sm text-slate-400">{t.common.loading}</div>
      ) : items.length === 0 ? (
        <EmptyStatePanel message={t.common.noData} />
      ) : (
        <div className="tm-panel p-5 overflow-x-auto">
          <table className="w-full min-w-[760px] text-xs">
            <thead>
              <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                <th className="pb-3 pr-3 font-medium">{t.reports.colReport}</th>
                <th className="pb-3 pr-3 font-medium whitespace-nowrap">{t.reports.colCategory}</th>
                <th className="pb-3 pr-3 font-medium whitespace-nowrap">{t.reports.colPrimaryMetric}</th>
                <th className="pb-3 pr-3 font-medium whitespace-nowrap">{t.reports.colSecondaryMetric}</th>
                <th className="pb-3 pr-3 font-medium whitespace-nowrap">{t.reports.colCreatedAt}</th>
                <th className="pb-3 font-medium text-right whitespace-nowrap">{t.reports.colExport}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1A2540]">
              {items.map((item) => {
                const badge = categoryBadge(item.entity_type);
                return (
                  <tr key={item.report_id} className="hover:bg-slate-800/30">
                    <td className="py-3 pr-3">
                      <div className="font-semibold text-slate-100">{item.title}</div>
                      <div className="text-[11px] text-slate-400 mt-0.5">{item.subtitle}</div>
                    </td>
                    <td className="py-3 pr-3 whitespace-nowrap">
                      <span
                        className={`inline-flex items-center whitespace-nowrap px-2.5 py-1 rounded-lg border font-medium ${badge.cls}`}
                      >
                        {badge.label}
                      </span>
                    </td>
                    <td className="py-3 pr-3 tm-mono font-semibold text-slate-100 whitespace-nowrap">
                      {item.primary_metric_value}
                    </td>
                    <td className="py-3 pr-3 tm-mono text-sky-300 whitespace-nowrap">
                      {item.secondary_metric_value}
                    </td>
                    <td className="py-3 pr-3 text-slate-400 whitespace-nowrap">
                      {formatIsoTimestamp(item.created_at)}
                    </td>
                    <td className="py-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <a
                          href={getReportExportDownloadUrl(item.report_id, ReportFormat.CSV)}
                          className="tm-btn-secondary px-2.5 py-1 inline-flex items-center gap-1 whitespace-nowrap"
                        >
                          <DownloadFileIcon className="w-3 h-3 shrink-0" />
                          <span>CSV</span>
                        </a>
                        <a
                          href={getReportExportDownloadUrl(item.report_id, ReportFormat.JSON)}
                          className="tm-btn-secondary px-2.5 py-1 inline-flex items-center gap-1 whitespace-nowrap"
                        >
                          <DownloadFileIcon className="w-3 h-3 shrink-0" />
                          <span>JSON</span>
                        </a>
                        <a
                          href={getReportExportDownloadUrl(item.report_id, ReportFormat.PDF)}
                          className="tm-btn-primary px-2.5 py-1 inline-flex items-center gap-1 whitespace-nowrap"
                        >
                          <DownloadFileIcon className="w-3 h-3 shrink-0" />
                          <span>PDF</span>
                        </a>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
