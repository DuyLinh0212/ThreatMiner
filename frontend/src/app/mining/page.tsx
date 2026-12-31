"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import {
  getAvailableDatasets,
  getDatasetStatsById,
  getMiningPresetConfigs,
  getSavedMiningModels,
} from "@/lib/apiClient";
import {
  DatasetStatsResponse,
  MiningModelSummary,
  MiningPresetConfig,
} from "@/types/threatminer";
import { MiningBuilderPanel } from "@/components/mining/MiningBuilderPanel";
import { RulesExplorerPanel } from "@/components/mining/RulesExplorerPanel";
import { AttackComparisonPanel } from "@/components/mining/AttackComparisonPanel";
import { SavedModelsPanel } from "@/components/mining/SavedModelsPanel";

type MiningTab = "explorer" | "builder" | "compare" | "models";

export default function RuleMiningPage() {
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState<MiningTab>("explorer");
  const [datasetStats, setDatasetStats] = useState<DatasetStatsResponse | null>(null);
  const [presets, setPresets] = useState<MiningPresetConfig[]>([]);
  const [models, setModels] = useState<MiningModelSummary[]>([]);
  const [activeModelId, setActiveModelId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const loadMiningWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [datasets, presetList, modelList] = await Promise.all([
        getAvailableDatasets(),
        getMiningPresetConfigs(),
        getSavedMiningModels(),
      ]);
      setPresets(presetList);
      setModels(modelList);
      if (modelList.length > 0 && activeModelId === null) {
        setActiveModelId(modelList[0].id);
      } else if (modelList.length === 0) {
        setActiveTab("builder");
      }
      if (datasets.length > 0) {
        const stats = await getDatasetStatsById(datasets[0].id);
        setDatasetStats(stats);
      }
    } finally {
      setLoading(false);
    }
  }, [activeModelId]);

  useEffect(() => {
    void loadMiningWorkspace();
  }, [loadMiningWorkspace]);

  const handleModelCreated = async (model: MiningModelSummary) => {
    const updatedModels = await getSavedMiningModels();
    setModels(updatedModels);
    setActiveModelId(model.id);
    setActiveTab("explorer");
  };

  const handleDeletedModel = async () => {
    const updatedModels = await getSavedMiningModels();
    setModels(updatedModels);
    setActiveModelId(updatedModels.length > 0 ? updatedModels[0].id : null);
  };

  const tabs: Array<{ id: MiningTab; label: string }> = [
    { id: "explorer", label: t.mining.tabExplorer },
    { id: "builder", label: t.mining.tabWorkspace },
    { id: "compare", label: t.mining.tabCompare },
    { id: "models", label: `${t.mining.tabModels} (${models.length})` },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex flex-wrap items-center gap-1.5 p-1 rounded-xl bg-[#0C1222] border border-[#1E2B48]">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`px-3.5 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                activeTab === tab.id
                  ? "bg-indigo-500 text-white shadow-sm"
                  : "text-slate-400 hover:text-slate-100"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {models.length > 0 && activeTab !== "builder" ? (
          <div className="flex flex-wrap items-center gap-2.5 w-full sm:w-auto">
            <label className="text-xs text-slate-400 whitespace-nowrap">{t.mining.activeModel}</label>
            <select
              value={activeModelId ?? ""}
              onChange={(e) => setActiveModelId(Number(e.target.value))}
              className="tm-input px-3 py-2 text-xs font-medium w-full sm:w-auto sm:min-w-[240px]"
            >
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.version}) — {m.rule_count} {t.common.rules}
                </option>
              ))}
            </select>
          </div>
        ) : null}
      </div>

      {loading && models.length === 0 && !datasetStats ? (
        <div className="tm-panel p-12 text-center text-sm text-slate-400">{t.common.loading}</div>
      ) : (
        <>
          {activeTab === "builder" ? (
            <MiningBuilderPanel
              datasetStats={datasetStats}
              presets={presets}
              onModelCreated={(m) => void handleModelCreated(m)}
            />
          ) : null}
          {activeTab === "explorer" ? <RulesExplorerPanel modelId={activeModelId} /> : null}
          {activeTab === "compare" ? <AttackComparisonPanel modelId={activeModelId} /> : null}
          {activeTab === "models" ? (
            <SavedModelsPanel
              models={models}
              activeModelId={activeModelId}
              onSelectModel={(id) => {
                setActiveModelId(id);
                setActiveTab("explorer");
              }}
              onDeletedModel={() => void handleDeletedModel()}
            />
          ) : null}
        </>
      )}
    </div>
  );
}
