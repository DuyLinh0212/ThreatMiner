"use client";

import React, { useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import { deleteSavedMiningModel, getMiningModelDetailById } from "@/lib/apiClient";
import { formatIsoTimestamp, formatPercentRatio } from "@/lib/formatters";
import { MiningModelDetail, MiningModelSummary } from "@/types/threatminer";
import { EmptyStatePanel } from "@/components/common/UiPrimitives";
import { CloseCrossIcon, InspectEyeIcon, TrashBinIcon } from "@/components/icons/ThreatIcons";

export function SavedModelsPanel({
  models,
  activeModelId,
  onSelectModel,
  onDeletedModel,
}: {
  models: MiningModelSummary[];
  activeModelId: number | null;
  onSelectModel: (id: number) => void;
  onDeletedModel: () => void;
}) {
  const { t } = useLanguage();
  const [detail, setDetail] = useState<MiningModelDetail | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const handleInspectModel = async (id: number) => {
    const res = await getMiningModelDetailById(id);
    setDetail(res);
  };

  const handleDeleteModel = async (id: number) => {
    setDeletingId(id);
    try {
      await deleteSavedMiningModel(id);
      onDeletedModel();
    } finally {
      setDeletingId(null);
    }
  };

  if (models.length === 0) {
    return <EmptyStatePanel message={t.common.noData} />;
  }

  return (
    <div className="space-y-4">
      <div className="tm-panel p-5 overflow-x-auto">
        <table className="w-full min-w-[740px] text-xs">
          <thead>
            <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
              <th className="pb-2.5 pr-3 font-medium">{t.mining.modelName}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.algorithmLabel}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.minSupport} / Conf</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.ruleCount}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.maxLift}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.reports.colCreatedAt}</th>
              <th className="pb-2.5 font-medium text-right">{t.common.actions}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1A2540]">
            {models.map((m) => (
              <tr
                key={m.id}
                className={`hover:bg-slate-800/30 ${
                  activeModelId === m.id ? "bg-indigo-500/10" : ""
                }`}
              >
                <td className="py-3 pr-3">
                  <button
                    type="button"
                    onClick={() => onSelectModel(m.id)}
                    className="text-left font-semibold text-slate-100 hover:text-indigo-300 cursor-pointer"
                  >
                    {m.name}{" "}
                    <span className="tm-mono text-[11px] text-indigo-300 font-normal">
                      ({m.version})
                    </span>
                  </button>
                </td>
                <td className="py-3 pr-3 text-slate-300 whitespace-nowrap">
                  <span>
                    {m.algorithm === "spark_fpgrowth"
                      ? "Spark FP-Growth"
                      : m.algorithm === "mlxtend_apriori"
                        ? "MLxtend Apriori"
                        : "MLxtend FP-Growth"}{" "}
                    ·{" "}
                    {m.discretization_method === "supervised_tree"
                      ? "Supervised Tree"
                      : m.discretization_method === "quantile"
                        ? "Quantile"
                        : "Equal Width"}
                  </span>
                  {m.class_balanced_mining ? (
                    <span className="ml-1.5 inline-flex items-center px-1.5 py-0.5 rounded bg-sky-500/15 border border-sky-400/35 text-[10px] text-sky-300 font-semibold">
                      Class-Balanced
                    </span>
                  ) : null}
                  {m.enable_cba_pruning ? (
                    <span className="ml-1.5 inline-flex items-center px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-400/35 text-[10px] text-emerald-300 font-semibold">
                      CBA Pruned
                    </span>
                  ) : null}
                  {m.hierarchical_two_stage ? (
                    <span className="ml-1.5 inline-flex items-center px-1.5 py-0.5 rounded bg-violet-500/15 border border-violet-400/35 text-[10px] text-violet-300 font-semibold">
                      2-Stage
                    </span>
                  ) : null}
                </td>
                <td className="py-3 pr-3 tm-mono text-slate-300">
                  {formatPercentRatio(m.min_support, 1)} / {formatPercentRatio(m.min_confidence, 0)}
                </td>
                <td className="py-3 pr-3 tm-mono text-indigo-300 font-semibold">{m.rule_count}</td>
                <td className="py-3 pr-3 tm-mono text-sky-300">{m.max_lift.toFixed(2)}x</td>
                <td className="py-3 pr-3 text-slate-400">{formatIsoTimestamp(m.created_at)}</td>
                <td className="py-3 text-right">
                  <div className="inline-flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void handleInspectModel(m.id)}
                      className="tm-btn-secondary px-2.5 py-1 inline-flex items-center gap-1 cursor-pointer"
                    >
                      <InspectEyeIcon className="w-3.5 h-3.5" />
                      <span>{t.common.details}</span>
                    </button>
                    <button
                      type="button"
                      disabled={deletingId === m.id}
                      onClick={() => void handleDeleteModel(m.id)}
                      className="p-1.5 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-300 hover:bg-rose-500/20 cursor-pointer"
                      aria-label={t.common.delete}
                    >
                      <TrashBinIcon className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {detail ? (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="tm-panel max-w-3xl w-full max-h-[85vh] flex flex-col p-6 gap-4">
            <div className="flex items-center justify-between border-b border-[#1E2B48] pb-3">
              <div className="text-sm font-semibold text-white">
                {detail.name} ({detail.version}) — {t.mining.learnedThresholds}
              </div>
              <button
                type="button"
                onClick={() => setDetail(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <CloseCrossIcon className="w-4 h-4" />
              </button>
            </div>
            <div className="overflow-y-auto space-y-2.5 pr-1">
              {Object.values(detail.discretization_thresholds).map((cfg) => (
                <div
                  key={cfg.feature}
                  className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <div className="font-semibold text-slate-100">{cfg.display_name}</div>
                    <div className="text-[11px] text-slate-400">
                      {cfg.is_numeric ? cfg.method : "Categorical"}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {cfg.is_numeric && cfg.labels
                      ? cfg.labels.map((lbl, idx) => {
                          const edges = cfg.edges ?? [];
                          const low = idx === 0 ? "-∞" : String(edges[idx - 1]);
                          const high = idx === cfg.labels!.length - 1 ? "+∞" : String(edges[idx]);
                          return (
                            <span
                              key={lbl}
                              className="px-2.5 py-1 rounded-lg bg-[#131C31] border border-[#233356] tm-mono text-[11px] text-sky-200"
                            >
                              {lbl}: ({low}, {high}]
                            </span>
                          );
                        })
                      : (cfg.categories ?? []).map((cat) => (
                          <span
                            key={cat}
                            className="px-2.5 py-1 rounded-lg bg-[#131C31] border border-[#233356] text-[11px] text-indigo-200"
                          >
                            {cat}
                          </span>
                        ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
