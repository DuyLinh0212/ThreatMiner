"use client";

import React, { useEffect, useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import {
  AlgorithmType,
  DatasetStatsResponse,
  DiscretizationMethod,
  MiningModelSummary,
  MiningPreset,
  MiningPresetConfig,
} from "@/types/threatminer";
import { runFpgrowthMiningJob } from "@/lib/apiClient";
import { formatReadableFeatureName } from "@/lib/formatters";
import { PlaySparkIcon, VerifiedCheckIcon } from "@/components/icons/ThreatIcons";

interface MiningBuilderPanelProps {
  datasetStats: DatasetStatsResponse | null;
  presets: MiningPresetConfig[];
  onModelCreated: (model: MiningModelSummary) => void;
}

function buildSuggestedModelName(
  algorithm: AlgorithmType,
  preset: MiningPreset,
  classBalanced: boolean,
  enableCba: boolean,
  twoStage: boolean,
  locale: "vi" | "en"
): string {
  const algoLabel =
    algorithm === AlgorithmType.SPARK_FPGROWTH
      ? "FP-Growth (Spark)"
      : algorithm === AlgorithmType.MLXTEND_APRIORI
        ? "Apriori (Python)"
        : "FP-Growth (Python)";

  if (twoStage) {
    return locale === "vi"
      ? "Hybrid SOC 2 tầng — Tùy chỉnh"
      : "Two-Stage Hybrid SOC — Custom";
  }
  if (enableCba) {
    return locale === "vi"
      ? `${algoLabel} + CBA — Tối ưu luật`
      : `${algoLabel} + CBA — Pruned`;
  }
  if (classBalanced) {
    return locale === "vi"
      ? `${algoLabel} — Cân bằng lớp hiếm`
      : `${algoLabel} — Class-Balanced`;
  }
  const presetNames: Record<MiningPreset, { vi: string; en: string }> = {
    [MiningPreset.CONSERVATIVE]: { vi: "Chặt chẽ", en: "Conservative" },
    [MiningPreset.BALANCED]: { vi: "Cân bằng", en: "Balanced" },
    [MiningPreset.EXPLORATORY]: { vi: "Mở rộng", en: "Exploratory" },
    [MiningPreset.CUSTOM]: { vi: "Tùy chỉnh", en: "Custom" },
  };
  return `${algoLabel} — ${presetNames[preset][locale]}`;
}

export function MiningBuilderPanel({
  datasetStats,
  presets,
  onModelCreated,
}: MiningBuilderPanelProps) {
  const { locale, t } = useLanguage();
  const [selectedFeatures, setSelectedFeatures] = useState<string[]>([]);
  const [discretizationMethod, setDiscretizationMethod] = useState<DiscretizationMethod>(
    DiscretizationMethod.QUANTILE
  );
  const [binCount, setBinCount] = useState<number>(3);
  const [trainRatio, setTrainRatio] = useState<number>(0.7);
  const [algorithm, setAlgorithm] = useState<AlgorithmType>(AlgorithmType.SPARK_FPGROWTH);
  const [preset, setPreset] = useState<MiningPreset>(MiningPreset.BALANCED);
  const [customNameEdited, setCustomNameEdited] = useState<boolean>(false);
  const [modelName, setModelName] = useState<string>("FP-Growth (Spark) — Cân bằng");
  const [minSupport, setMinSupport] = useState<number>(0.015);
  const [minConfidence, setMinConfidence] = useState<number>(0.65);
  const [minLift, setMinLift] = useState<number>(1.2);
  const [maxRuleLength, setMaxRuleLength] = useState<number>(4);
  const [includeBenign, setIncludeBenign] = useState<boolean>(true);
  const [classBalanced, setClassBalanced] = useState<boolean>(false);
  const [enableCbaPruning, setEnableCbaPruning] = useState<boolean>(false);
  const [hierarchicalTwoStage, setHierarchicalTwoStage] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!customNameEdited) {
      setModelName(
        buildSuggestedModelName(
          algorithm,
          preset,
          classBalanced,
          enableCbaPruning,
          hierarchicalTwoStage,
          locale
        )
      );
    }
  }, [algorithm, preset, classBalanced, enableCbaPruning, hierarchicalTwoStage, locale, customNameEdited]);

  useEffect(() => {
    if (datasetStats && selectedFeatures.length === 0) {
      setSelectedFeatures(datasetStats.recommended_features.slice(0, 12));
    }
  }, [datasetStats, selectedFeatures.length]);

  const applyPresetConfig = (cfg: MiningPresetConfig) => {
    setPreset(cfg.preset);
    setMinSupport(cfg.min_support);
    setMinConfidence(cfg.min_confidence);
    setMinLift(cfg.min_lift);
    setMaxRuleLength(cfg.max_rule_length);
    setBinCount(cfg.bin_count);
    setDiscretizationMethod(cfg.discretization_method);
  };

  const toggleFeatureSelection = (featureName: string) => {
    setSelectedFeatures((prev) =>
      prev.includes(featureName)
        ? prev.filter((item) => item !== featureName)
        : prev.length < 20
          ? [...prev, featureName]
          : prev
    );
  };

  const handleRunMiningSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!datasetStats || selectedFeatures.length < 2) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const created = await runFpgrowthMiningJob({
        dataset_id: datasetStats.dataset.id,
        model_name: modelName.trim() || "FP-Growth — Tùy chỉnh",
        algorithm,
        preset,
        selected_features: selectedFeatures,
        discretization_method: discretizationMethod,
        bin_count: binCount,
        train_ratio: trainRatio,
        random_seed: 42,
        min_support: minSupport,
        min_confidence: minConfidence,
        min_lift: minLift,
        max_rule_length: maxRuleLength,
        include_benign_rules: includeBenign,
        class_balanced_mining: classBalanced,
        enable_cba_pruning: enableCbaPruning,
        hierarchical_two_stage: hierarchicalTwoStage,
      });
      onModelCreated(created);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Mining job failed");
    } finally {
      setSubmitting(false);
    }
  };

  const presetLabelMap: Record<MiningPreset, string> = {
    [MiningPreset.CONSERVATIVE]: t.mining.presetConservative,
    [MiningPreset.BALANCED]: t.mining.presetBalanced,
    [MiningPreset.EXPLORATORY]: t.mining.presetExploratory,
    [MiningPreset.CUSTOM]: t.mining.presetCustom,
  };

  const selectableFeatures = datasetStats?.all_selectable_features ?? [];

  return (
    <form onSubmit={handleRunMiningSubmit} className="grid grid-cols-1 xl:grid-cols-12 gap-5">
      <div className="xl:col-span-7 tm-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-sm font-semibold text-slate-100">
            {t.mining.transactionBuilder}
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="tm-mono text-indigo-300 font-semibold">
              {selectedFeatures.length} {t.mining.selectedFeaturesCount}
            </span>
            <button
              type="button"
              onClick={() => setSelectedFeatures(datasetStats?.recommended_features ?? [])}
              className="tm-btn-secondary px-2.5 py-1 text-[11px] cursor-pointer"
            >
              {t.mining.selectRecommended}
            </button>
            <button
              type="button"
              onClick={() => setSelectedFeatures([])}
              className="tm-btn-secondary px-2.5 py-1 text-[11px] cursor-pointer"
            >
              {t.mining.clearSelection}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 max-h-[245px] overflow-y-auto p-3 rounded-xl bg-[#0B1121] border border-[#1E2B48]">
          {selectableFeatures.map((feat) => {
            const active = selectedFeatures.includes(feat);
            return (
              <button
                key={feat}
                type="button"
                onClick={() => toggleFeatureSelection(feat)}
                className={`px-2.5 py-1.5 rounded-lg text-xs border transition-colors cursor-pointer ${
                  active
                    ? "bg-indigo-500/20 border-indigo-400/60 text-indigo-100 font-medium"
                    : "bg-[#11182B] border-[#1E2B48] text-slate-400 hover:text-slate-200 hover:border-slate-600"
                }`}
              >
                {formatReadableFeatureName(feat)}
              </button>
            );
          })}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">
              {t.mining.discretizationMethod}
            </label>
            <select
              value={discretizationMethod}
              onChange={(e) => setDiscretizationMethod(e.target.value as DiscretizationMethod)}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              <option value={DiscretizationMethod.QUANTILE}>{t.mining.methodQuantile}</option>
              <option value={DiscretizationMethod.EQUAL_WIDTH}>{t.mining.methodEqualWidth}</option>
              <option value={DiscretizationMethod.SUPERVISED_TREE}>
                {t.mining.methodSupervisedTree}
              </option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">{t.mining.binCount}</label>
            <select
              value={binCount}
              onChange={(e) => setBinCount(Number(e.target.value))}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              <option value={2}>2 (Low / High)</option>
              <option value={3}>3 (Low / Medium / High)</option>
              <option value={4}>4 (VeryLow → VeryHigh)</option>
              <option value={5}>5 (VeryLow → VeryHigh)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">
              {t.mining.trainRatio}: {(trainRatio * 100).toFixed(0)}% / {((1 - trainRatio) * 100).toFixed(0)}%
            </label>
            <input
              type="range"
              min={0.6}
              max={0.85}
              step={0.05}
              value={trainRatio}
              onChange={(e) => setTrainRatio(Number(e.target.value))}
              className="w-full accent-indigo-500 mt-2"
            />
          </div>
        </div>

        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/25 px-3.5 py-2.5 flex items-start gap-2.5 text-xs text-emerald-200">
          <VerifiedCheckIcon className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
          <span>{t.mining.leakageNote}</span>
        </div>
      </div>

      <div className="xl:col-span-5 tm-panel p-5 space-y-4">
        <div className="text-sm font-semibold text-slate-100">{t.mining.miningConfig}</div>

        <div>
          <label className="block text-xs text-slate-400 mb-1.5">{t.mining.presetLabel}</label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {presets.map((cfg) => (
              <button
                key={cfg.preset}
                type="button"
                onClick={() => applyPresetConfig(cfg)}
                className={`px-2.5 py-2 rounded-xl text-xs font-medium border transition-colors cursor-pointer ${
                  preset === cfg.preset
                    ? "bg-indigo-500/20 border-indigo-400 text-white"
                    : "bg-[#0B1121] border-[#1E2B48] text-slate-400 hover:text-slate-200"
                }`}
              >
                {presetLabelMap[cfg.preset]}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">{t.mining.modelName}</label>
            <input
              type="text"
              value={modelName}
              onChange={(e) => {
                setCustomNameEdited(true);
                setModelName(e.target.value);
              }}
              className="tm-input w-full px-3 py-2 text-xs"
              required
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">{t.mining.algorithmLabel}</label>
            <select
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value as AlgorithmType)}
              className="tm-input w-full px-3 py-2 text-xs"
            >
              <option value={AlgorithmType.SPARK_FPGROWTH}>{t.mining.algoSpark}</option>
              <option value={AlgorithmType.MLXTEND_FPGROWTH}>{t.mining.algoMlxtend}</option>
              <option value={AlgorithmType.MLXTEND_APRIORI}>{t.mining.algoApriori}</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="flex justify-between text-xs text-slate-400 mb-1">
              <span>{t.mining.minSupport}</span>
              <span className="tm-mono text-indigo-300">{(minSupport * 100).toFixed(1)}%</span>
            </label>
            <input
              type="range"
              min={0.005}
              max={0.15}
              step={0.005}
              value={minSupport}
              onChange={(e) => {
                setPreset(MiningPreset.CUSTOM);
                setMinSupport(Number(e.target.value));
              }}
              className="w-full accent-indigo-500"
            />
          </div>

          <div>
            <label className="flex justify-between text-xs text-slate-400 mb-1">
              <span>{t.mining.minConfidence}</span>
              <span className="tm-mono text-indigo-300">{(minConfidence * 100).toFixed(0)}%</span>
            </label>
            <input
              type="range"
              min={0.35}
              max={0.98}
              step={0.05}
              value={minConfidence}
              onChange={(e) => {
                setPreset(MiningPreset.CUSTOM);
                setMinConfidence(Number(e.target.value));
              }}
              className="w-full accent-indigo-500"
            />
          </div>

          <div>
            <label className="flex justify-between text-xs text-slate-400 mb-1">
              <span>{t.mining.minLift}</span>
              <span className="tm-mono text-sky-300">{minLift.toFixed(2)}x</span>
            </label>
            <input
              type="range"
              min={1.0}
              max={5.0}
              step={0.1}
              value={minLift}
              onChange={(e) => {
                setPreset(MiningPreset.CUSTOM);
                setMinLift(Number(e.target.value));
              }}
              className="w-full accent-sky-400"
            />
          </div>

          <div>
            <label className="flex justify-between text-xs text-slate-400 mb-1">
              <span>{t.mining.maxRuleLength}</span>
              <span className="tm-mono text-sky-300">{maxRuleLength}</span>
            </label>
            <input
              type="range"
              min={2}
              max={6}
              step={1}
              value={maxRuleLength}
              onChange={(e) => {
                setPreset(MiningPreset.CUSTOM);
                setMaxRuleLength(Number(e.target.value));
              }}
              className="w-full accent-sky-400"
            />
          </div>
        </div>

        <div className="space-y-2">
          <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={includeBenign}
              onChange={(e) => setIncludeBenign(e.target.checked)}
              className="accent-indigo-500"
            />
            <span>{t.mining.includeBenign}</span>
          </label>
          <label className="flex items-center gap-2 text-xs text-sky-200 cursor-pointer">
            <input
              type="checkbox"
              checked={classBalanced}
              onChange={(e) => setClassBalanced(e.target.checked)}
              className="accent-sky-400"
            />
            <span>{t.mining.classBalancedMining}</span>
          </label>
          <label className="flex items-center gap-2 text-xs text-emerald-200 cursor-pointer">
            <input
              type="checkbox"
              checked={enableCbaPruning}
              onChange={(e) => setEnableCbaPruning(e.target.checked)}
              className="accent-emerald-400"
            />
            <span>{t.mining.enableCbaPruning}</span>
          </label>
          <label className="flex items-center gap-2 text-xs text-violet-200 cursor-pointer">
            <input
              type="checkbox"
              checked={hierarchicalTwoStage}
              onChange={(e) => setHierarchicalTwoStage(e.target.checked)}
              className="accent-violet-400"
            />
            <span>{t.mining.hierarchicalTwoStage}</span>
          </label>
        </div>

        {errorMsg ? (
          <div className="rounded-xl bg-rose-500/15 border border-rose-500/35 px-3 py-2 text-xs text-rose-200">
            {errorMsg}
          </div>
        ) : null}

        <button
          type="submit"
          disabled={submitting || selectedFeatures.length < 2 || !datasetStats}
          className="tm-btn-primary w-full py-2.5 px-4 text-xs inline-flex items-center justify-center gap-2 cursor-pointer"
        >
          <PlaySparkIcon className="w-4 h-4" />
          <span>{submitting ? t.mining.runningMining : t.mining.runMiningBtn}</span>
        </button>
      </div>
    </form>
  );
}
