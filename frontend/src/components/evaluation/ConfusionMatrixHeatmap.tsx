"use client";

import React from "react";
import { useLanguage } from "@/context/LanguageContext";
import { formatIntegerCount } from "@/lib/formatters";

interface ConfusionMatrixHeatmapProps {
  actualLabels: string[];
  predictedLabels: string[];
  matrix: number[][];
}

export function ConfusionMatrixHeatmap({
  actualLabels,
  predictedLabels,
  matrix,
}: ConfusionMatrixHeatmapProps) {
  const { t } = useLanguage();
  if (!actualLabels.length || !matrix.length) {
    return (
      <div className="py-12 text-center text-sm text-slate-400">{t.common.noData}</div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <div className="text-[11px] text-slate-400 mb-2 flex items-center justify-between">
        <span>
          {t.evaluation.actualAxis} (rows) × {t.evaluation.predictedAxis} (columns)
        </span>
      </div>
      <table className="w-full border-collapse text-[11px]">
        <thead>
          <tr>
            <th className="p-2 text-left text-slate-400 bg-[#0B1121] border border-[#1E2B48] sticky left-0 z-10 min-w-[125px]">
              {t.evaluation.actualAxis}
            </th>
            {predictedLabels.map((pred) => (
              <th
                key={pred}
                className="p-2 text-center text-slate-300 bg-[#0B1121] border border-[#1E2B48] font-medium min-w-[82px]"
              >
                <span className="block truncate max-w-[92px]" title={pred}>
                  {pred}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {actualLabels.map((actual, rIdx) => {
            const row = matrix[rIdx] ?? [];
            const rowTotal = Math.max(
              row.reduce((sum, v) => sum + v, 0),
              1
            );
            return (
              <tr key={actual}>
                <td className="p-2 font-medium text-slate-200 bg-[#0D1426] border border-[#1E2B48] sticky left-0 z-10 truncate max-w-[140px]">
                  {actual}
                </td>
                {predictedLabels.map((pred, cIdx) => {
                  const val = row[cIdx] ?? 0;
                  const ratio = val / rowTotal;
                  const isDiagonal = actual === pred;
                  const isUncovered = pred === "Uncovered";

                  let bgStyle = "rgba(15, 23, 42, 0.55)";
                  let textColor = "text-slate-500";
                  if (val > 0) {
                    if (isDiagonal) {
                      bgStyle = `rgba(16, 185, 129, ${Math.min(0.18 + ratio * 0.72, 0.88)})`;
                      textColor = "text-emerald-50 font-semibold";
                    } else if (isUncovered) {
                      bgStyle = `rgba(245, 158, 11, ${Math.min(0.14 + ratio * 0.6, 0.74)})`;
                      textColor = "text-amber-100 font-medium";
                    } else {
                      bgStyle = `rgba(244, 63, 94, ${Math.min(0.14 + ratio * 0.65, 0.78)})`;
                      textColor = "text-rose-100 font-medium";
                    }
                  }

                  return (
                    <td
                      key={`${actual}-${pred}`}
                      style={{ backgroundColor: bgStyle }}
                      className={`p-2 text-center border border-[#1E2B48] tm-mono ${textColor}`}
                      title={`${actual} → ${pred}: ${val} (${(ratio * 100).toFixed(1)}%)`}
                    >
                      {formatIntegerCount(val)}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
