"use client";

import React from "react";
import { useLanguage } from "@/context/LanguageContext";
import {
  formatPercentRatio,
  formatReadableFeatureName,
  formatReadableRuleItem,
  getTrafficBadgeClass,
} from "@/lib/formatters";
import { DetectionFlowItem, DetectionVerdict } from "@/types/threatminer";
import { CloseCrossIcon } from "@/components/icons/ThreatIcons";

export function FlowForensicModal({
  flow,
  onClose,
}: {
  flow: DetectionFlowItem | null;
  onClose: () => void;
}) {
  const { t } = useLanguage();
  if (!flow) return null;

  const verdictColor =
    flow.verdict === DetectionVerdict.PREDICTED_ATTACK
      ? "bg-rose-500/15 text-rose-300 border-rose-500/40"
      : flow.verdict === DetectionVerdict.NO_ALERT
        ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
        : "bg-amber-500/15 text-amber-300 border-amber-500/40";

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="tm-panel max-w-4xl w-full max-h-[88vh] flex flex-col p-6 gap-5">
        <div className="flex items-center justify-between border-b border-[#1E2B48] pb-3.5">
          <div className="flex flex-wrap items-center gap-2.5 min-w-0">
            <span className="text-sm font-bold text-white truncate">
              {flow.src_ip || flow.flow_identifier}
              {flow.dst_ip ? ` → ${flow.dst_ip}` : ""}
            </span>
            <span className={`px-2.5 py-0.5 rounded-lg border text-xs font-semibold ${verdictColor}`}>
              {flow.predicted_label}
            </span>
            {flow.matched_rule_code ? (
              <span className="tm-mono text-xs px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300">
                {flow.matched_rule_code}
              </span>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
          >
            <CloseCrossIcon className="w-4 h-4" />
          </button>
        </div>

        <div className="overflow-y-auto space-y-5 pr-1">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-4 space-y-2 text-xs">
              <div className="font-semibold text-slate-200 mb-2">{t.detection.flowInfo}</div>
              <div className="flex justify-between">
                <span className="text-slate-400">Row #</span>
                <span className="tm-mono text-slate-200">{flow.row_index}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-slate-400">Flow ID</span>
                <span className="tm-mono text-slate-200 truncate">{flow.flow_identifier}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Source / Destination</span>
                <span className="tm-mono text-sky-300">
                  {flow.src_ip || "—"} → {flow.dst_ip || "—"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Protocol</span>
                <span className="tm-mono text-slate-200">{flow.protocol || "—"}</span>
              </div>
              {flow.actual_label ? (
                <div className="flex justify-between">
                  <span className="text-slate-400">Actual Label</span>
                  <span
                    className={`px-2 py-0.5 rounded border text-[11px] ${getTrafficBadgeClass(
                      flow.actual_label
                    )}`}
                  >
                    {flow.actual_label}
                  </span>
                </div>
              ) : null}
            </div>

            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-4 space-y-2.5 text-xs">
              <div className="font-semibold text-slate-200">{t.detection.matchedRuleSection}</div>
              {flow.triggered_rules.length === 0 ? (
                <div className="text-amber-300 py-3">{t.evaluation.verdictUncovered}</div>
              ) : (
                <div className="space-y-2">
                  {flow.triggered_rules.map((rule, idx) => (
                    <div
                      key={`${rule.rule_code}-${idx}`}
                      className={`p-2.5 rounded-lg border ${
                        idx === 0
                          ? "bg-indigo-500/10 border-indigo-400/40"
                          : "bg-[#11182B] border-[#1E2B48]"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="tm-mono font-semibold text-indigo-300">
                          {rule.rule_code} {idx === 0 ? "★" : ""}
                        </span>
                        <span
                          className={`px-2 py-0.5 rounded border text-[11px] ${getTrafficBadgeClass(
                            rule.consequent_label
                          )}`}
                        >
                          {rule.consequent_label}
                        </span>
                      </div>
                      <div className="flex items-center gap-3 tm-mono text-[11px] text-slate-300">
                        <span>Supp: {formatPercentRatio(rule.support, 2)}</span>
                        <span>Conf: {formatPercentRatio(rule.confidence, 1)}</span>
                        <span>Lift: {rule.lift.toFixed(2)}x</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-4 space-y-3">
            <div className="text-xs font-semibold text-slate-200">{t.detection.featureEvidence}</div>
            <div className="flex flex-wrap gap-2">
              {flow.discretized_items.map((item) => {
                const isMatched = flow.matched_antecedents.includes(item);
                const parsed = formatReadableRuleItem(item);
                return (
                  <span
                    key={item}
                    className={`px-2.5 py-1 rounded-lg border text-xs ${
                      isMatched
                        ? "bg-rose-500/15 border-rose-400/50 text-rose-100 font-semibold"
                        : "bg-[#11182B] border-[#1E2B48] text-slate-300"
                    }`}
                  >
                    {parsed.feature}: <span className="text-sky-300">{parsed.bucket}</span>
                  </span>
                );
              })}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2.5 pt-2">
              {Object.entries(flow.raw_feature_snapshot).map(([key, val]) => (
                <div
                  key={key}
                  className="rounded-lg bg-[#11182B] border border-[#1E2B48] px-3 py-2 text-xs"
                >
                  <div className="text-[11px] text-slate-400 truncate">
                    {formatReadableFeatureName(key)}
                  </div>
                  <div className="mt-0.5 tm-mono font-semibold text-slate-100 truncate">
                    {val === null || val === undefined ? "—" : String(val)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
