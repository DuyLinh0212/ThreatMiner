"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import { compareRulesAcrossAttackGroups } from "@/lib/apiClient";
import {
  formatPercentRatio,
  formatReadableFeatureName,
  getTrafficBadgeClass,
} from "@/lib/formatters";
import { AttackGroupComparisonItem } from "@/types/threatminer";
import { EmptyStatePanel } from "@/components/common/UiPrimitives";

export function AttackComparisonPanel({ modelId }: { modelId: number | null }) {
  const { t } = useLanguage();
  const [groups, setGroups] = useState<AttackGroupComparisonItem[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (modelId === null) return;
    setLoading(true);
    compareRulesAcrossAttackGroups(modelId)
      .then((res) => setGroups(res.groups))
      .finally(() => setLoading(false));
  }, [modelId]);

  if (loading) {
    return <div className="tm-panel p-10 text-center text-sm text-slate-400">{t.common.loading}</div>;
  }

  if (groups.length === 0) {
    return <EmptyStatePanel message={t.common.noData} />;
  }

  const chartData = groups.map((g) => ({
    attack: g.attack_label,
    maxLift: g.max_lift,
    avgLift: g.avg_lift,
    confidencePct: Number((g.avg_confidence * 100).toFixed(1)),
    ruleCount: g.rule_count,
  }));

  return (
    <div className="space-y-5">
      <div className="tm-panel p-5">
        <div className="text-sm font-semibold text-slate-100 mb-4">
          {t.mining.compareAttackTitle}
        </div>
        <div className="h-[290px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 16, left: -10, bottom: 20 }}>
              <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="attack" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
              <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0F172A",
                  border: "1px solid #253559",
                  borderRadius: "10px",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              <Bar dataKey="maxLift" name={t.mining.maxLift} fill="#6366F1" radius={[6, 6, 0, 0]} />
              <Bar dataKey="avgLift" name={t.mining.avgLift} fill="#38BDF8" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="tm-panel p-5 overflow-x-auto">
        <table className="w-full min-w-[760px] text-xs">
          <thead>
            <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
              <th className="pb-2.5 pr-3 font-medium">{t.mining.filterAttackType}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.ruleCount}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.avgConfidence}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.avgLift}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.maxLift}</th>
              <th className="pb-2.5 pr-3 font-medium">{t.mining.maxItems}</th>
              <th className="pb-2.5 font-medium">{t.mining.topFeatures}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1A2540]">
            {groups.map((grp) => (
              <tr key={grp.attack_label} className="hover:bg-slate-800/30">
                <td className="py-3 pr-3">
                  <span
                    className={`px-2.5 py-1 rounded-lg border font-semibold ${getTrafficBadgeClass(
                      grp.attack_label
                    )}`}
                  >
                    {grp.attack_label}
                  </span>
                </td>
                <td className="py-3 pr-3 tm-mono text-slate-200 font-semibold">{grp.rule_count}</td>
                <td className="py-3 pr-3 tm-mono text-emerald-300">
                  {formatPercentRatio(grp.avg_confidence, 1)}
                </td>
                <td className="py-3 pr-3 tm-mono text-sky-300">{grp.avg_lift.toFixed(2)}x</td>
                <td className="py-3 pr-3 tm-mono text-indigo-300 font-bold">
                  {grp.max_lift.toFixed(2)}x
                </td>
                <td className="py-3 pr-3 tm-mono text-slate-300">{grp.max_item_count}</td>
                <td className="py-3">
                  <div className="flex flex-wrap gap-1.5">
                    {grp.top_features.map((feat) => (
                      <span
                        key={feat}
                        className="px-2 py-0.5 rounded bg-[#0B1224] border border-[#223254] text-[11px] text-slate-300"
                      >
                        {formatReadableFeatureName(feat)}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
