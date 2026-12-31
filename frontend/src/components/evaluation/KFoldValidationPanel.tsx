"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "@/context/LanguageContext";
import {
  getKFoldValidationHistory,
  runStratifiedKFoldValidation,
} from "@/lib/apiClient";
import { formatIntegerCount, formatPercentRatio } from "@/lib/formatters";
import {
  ConflictResolutionStrategy,
  KFoldValidationItem,
  MiningModelSummary,
} from "@/types/threatminer";
import { PlaySparkIcon, VerifiedCheckIcon } from "@/components/icons/ThreatIcons";

export function KFoldValidationPanel({
  models,
  selectedModelId,
  strategy,
  enableMlFallback = false,
}: {
  models: MiningModelSummary[];
  selectedModelId: number | null;
  strategy: ConflictResolutionStrategy;
  enableMlFallback?: boolean;
}) {
  const { t } = useLanguage();
  const [runs, setRuns] = useState<KFoldValidationItem[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [nSplits, setNSplits] = useState<number>(5);
  const [running, setRunning] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadKFoldHistory = useCallback(async () => {
    const list = await getKFoldValidationHistory();
    setRuns(list);
    if (list.length > 0 && activeId === null) {
      setActiveId(list[0].id);
    }
  }, [activeId]);

  useEffect(() => {
    void loadKFoldHistory();
  }, [loadKFoldHistory]);

  const handleRunKFold = async () => {
    if (selectedModelId === null) return;
    setRunning(true);
    setErrorMsg(null);
    try {
      const created = await runStratifiedKFoldValidation({
        mining_model_id: selectedModelId,
        n_splits: nSplits,
        conflict_strategy: strategy,
        enable_ml_fallback: enableMlFallback,
      });
      const updated = await getKFoldValidationHistory();
      setRuns(updated);
      setActiveId(created.id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "K-Fold validation failed");
    } finally {
      setRunning(false);
    }
  };

  const activeRun = runs.find((r) => r.id === activeId) ?? runs[0] ?? null;
  const chartData = (activeRun?.fold_metrics ?? []).map((f) => ({
    fold: `Fold ${f.fold}`,
    accuracy: Number((f.accuracy * 100).toFixed(1)),
    attackF1: Number((f.f1_score * 100).toFixed(1)),
    macroF1: Number((f.macro_f1 * 100).toFixed(1)),
    coverage: Number((f.coverage * 100).toFixed(1)),
  }));

  return (
    <div className="tm-panel p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="text-sm font-semibold text-slate-100">{t.evaluation.kfoldTitle}</div>
        <div className="flex flex-wrap items-center gap-2.5">
          {runs.length > 0 ? (
            <select
              value={activeRun?.id ?? ""}
              onChange={(e) => setActiveId(Number(e.target.value))}
              className="tm-input px-3 py-1.5 text-xs"
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  #{r.id} · {r.model_name} ({r.n_splits}-Fold · Macro-F1{" "}
                  {(r.mean_macro_f1 * 100).toFixed(1)}%)
                </option>
              ))}
            </select>
          ) : null}

          <select
            value={nSplits}
            onChange={(e) => setNSplits(Number(e.target.value))}
            className="tm-input px-3 py-1.5 text-xs"
          >
            <option value={3}>3-Fold</option>
            <option value={5}>5-Fold</option>
            <option value={10}>10-Fold</option>
          </select>

          <button
            type="button"
            disabled={running || selectedModelId === null || models.length === 0}
            onClick={() => void handleRunKFold()}
            className="tm-btn-primary px-3.5 py-1.5 text-xs inline-flex items-center gap-1.5 whitespace-nowrap cursor-pointer"
          >
            <PlaySparkIcon className="w-3.5 h-3.5 shrink-0" />
            <span>{running ? t.evaluation.runningKfold : t.evaluation.runKfoldBtn}</span>
          </button>
        </div>
      </div>

      <div className="rounded-xl bg-sky-500/10 border border-sky-500/25 px-3.5 py-2.5 flex items-start gap-2.5 text-xs text-sky-200">
        <VerifiedCheckIcon className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
        <span>{t.evaluation.kfoldNote}</span>
      </div>

      {errorMsg ? (
        <div className="rounded-xl bg-rose-500/15 border border-rose-500/35 px-3.5 py-2 text-xs text-rose-200">
          {errorMsg}
        </div>
      ) : null}

      {!activeRun ? (
        <div className="py-8 text-center text-sm text-slate-400">{t.common.noData}</div>
      ) : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-3">
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
              <div className="text-[11px] text-slate-400">Accuracy (Mean ± Std)</div>
              <div className="mt-1 text-base font-bold tm-mono text-emerald-300">
                {formatPercentRatio(activeRun.mean_accuracy, 1)} ±{" "}
                {formatPercentRatio(activeRun.std_accuracy, 2)}
              </div>
            </div>
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
              <div className="text-[11px] text-slate-400">Attack F1 (Mean ± Std)</div>
              <div className="mt-1 text-base font-bold tm-mono text-indigo-300">
                {formatPercentRatio(activeRun.mean_f1_score, 1)} ±{" "}
                {formatPercentRatio(activeRun.std_f1_score, 2)}
              </div>
            </div>
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
              <div className="text-[11px] text-slate-400">Macro-F1 (Mean ± Std)</div>
              <div className="mt-1 text-base font-bold tm-mono text-sky-300">
                {formatPercentRatio(activeRun.mean_macro_f1, 1)} ±{" "}
                {formatPercentRatio(activeRun.std_macro_f1, 2)}
              </div>
            </div>
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
              <div className="text-[11px] text-slate-400">FPR (Mean ± Std)</div>
              <div className="mt-1 text-base font-bold tm-mono text-rose-300">
                {formatPercentRatio(activeRun.mean_fpr, 2)} ±{" "}
                {formatPercentRatio(activeRun.std_fpr, 2)}
              </div>
            </div>
            <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3">
              <div className="text-[11px] text-slate-400">Coverage (Mean ± Std)</div>
              <div className="mt-1 text-base font-bold tm-mono text-amber-300">
                {formatPercentRatio(activeRun.mean_coverage, 1)} ±{" "}
                {formatPercentRatio(activeRun.std_coverage, 2)}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            <div className="xl:col-span-5 h-[240px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                  <CartesianGrid stroke="#1E2B48" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="fold" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0F172A",
                      border: "1px solid #253559",
                      borderRadius: "10px",
                      fontSize: "12px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                  <Line type="monotone" dataKey="accuracy" name="Accuracy (%)" stroke="#10B981" strokeWidth={2} isAnimationActive={false} />
                  <Line type="monotone" dataKey="attackF1" name="Attack F1 (%)" stroke="#6366F1" strokeWidth={2} isAnimationActive={false} />
                  <Line type="monotone" dataKey="macroF1" name="Macro-F1 (%)" stroke="#38BDF8" strokeWidth={2} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="xl:col-span-7 overflow-x-auto">
              <table className="w-full min-w-[600px] text-xs">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-[#1E2B48]">
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">{t.evaluation.kfoldFoldCol}</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">{t.evaluation.kfoldTrainValCol}</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">{t.mining.ruleCount}</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">Accuracy</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">Attack F1</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">Macro-F1</th>
                    <th className="pb-2 pr-2 font-medium whitespace-nowrap">FPR</th>
                    <th className="pb-2 font-medium text-right whitespace-nowrap">Coverage</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1A2540]">
                  {activeRun.fold_metrics.map((f) => (
                    <tr key={f.fold} className="hover:bg-slate-800/30">
                      <td className="py-2 pr-2 tm-mono font-semibold text-indigo-300 whitespace-nowrap">
                        Fold {f.fold}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-slate-400 whitespace-nowrap">
                        {formatIntegerCount(f.train_size)} / {formatIntegerCount(f.val_size)}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-slate-200 whitespace-nowrap">
                        {f.rule_count}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-emerald-300 whitespace-nowrap">
                        {formatPercentRatio(f.accuracy, 1)}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-indigo-300 font-semibold whitespace-nowrap">
                        {formatPercentRatio(f.f1_score, 1)}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-sky-300 font-semibold whitespace-nowrap">
                        {formatPercentRatio(f.macro_f1, 1)}
                      </td>
                      <td className="py-2 pr-2 tm-mono text-rose-300 whitespace-nowrap">
                        {formatPercentRatio(f.false_positive_rate, 2)}
                      </td>
                      <td className="py-2 text-right tm-mono text-amber-300 whitespace-nowrap">
                        {formatPercentRatio(f.coverage, 1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
