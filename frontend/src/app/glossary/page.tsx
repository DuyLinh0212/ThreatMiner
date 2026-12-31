"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import { getThreatGlossaryCatalog } from "@/lib/apiClient";
import { formatIntegerCount } from "@/lib/formatters";
import {
  AttackCategory,
  FeatureGroup,
  GlossaryResponse,
  GlossaryTabMode,
  SeverityLevel,
} from "@/types/threatminer";
import {
  FeatureGlossaryCard,
  GlossaryFilterBar,
  LabelGlossaryCard,
} from "@/components/glossary/GlossaryCards";

export default function GlossaryPage() {
  const { locale, t } = useLanguage();
  const [activeTab, setActiveTab] = useState<GlossaryTabMode>(GlossaryTabMode.LABELS);
  const [searchInput, setSearchInput] = useState<string>("");
  const [debouncedSearch, setDebouncedSearch] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<AttackCategory | "">("");
  const [selectedSeverity, setSelectedSeverity] = useState<SeverityLevel | "">("");
  const [selectedFeatureGroup, setSelectedFeatureGroup] = useState<FeatureGroup | "">("");
  const [catalog, setCatalog] = useState<GlossaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(searchInput.trim()), 220);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const fetchGlossaryCatalogData = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const response = await getThreatGlossaryCatalog({
        category: selectedCategory || undefined,
        severity: selectedSeverity || undefined,
        featureGroup: selectedFeatureGroup || undefined,
        search: debouncedSearch || undefined,
      });
      setCatalog(response);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load glossary");
    } finally {
      setLoading(false);
    }
  }, [selectedCategory, selectedSeverity, selectedFeatureGroup, debouncedSearch]);

  useEffect(() => {
    fetchGlossaryCatalogData();
  }, [fetchGlossaryCatalogData]);

  const resetGlossaryFilters = () => {
    setSearchInput("");
    setDebouncedSearch("");
    setSelectedCategory("");
    setSelectedSeverity("");
    setSelectedFeatureGroup("");
  };

  const labels = catalog?.labels ?? [];
  const features = catalog?.features ?? [];
  const attackLabelCount = labels.filter((l) => l.category !== AttackCategory.NORMAL).length;
  const hasActiveFilter = Boolean(
    searchInput || selectedCategory || selectedSeverity || selectedFeatureGroup
  );

  return (
    <div className="space-y-5">
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="tm-panel px-4 py-3.5">
          <div className="text-[11px] font-medium text-slate-400">{t.glossary.kpiDatasetFlows}</div>
          <div className="mt-1 text-xl font-bold text-white tm-mono">
            {catalog ? formatIntegerCount(catalog.total_records) : "—"}
          </div>
        </div>
        <div className="tm-panel px-4 py-3.5">
          <div className="text-[11px] font-medium text-slate-400">{t.glossary.kpiTotalLabels}</div>
          <div className="mt-1 text-xl font-bold text-indigo-300 tm-mono">{labels.length}</div>
        </div>
        <div className="tm-panel px-4 py-3.5">
          <div className="text-[11px] font-medium text-slate-400">{t.glossary.kpiAttackLabels}</div>
          <div className="mt-1 text-xl font-bold text-rose-300 tm-mono">{attackLabelCount}</div>
        </div>
        <div className="tm-panel px-4 py-3.5">
          <div className="text-[11px] font-medium text-slate-400">{t.glossary.kpiCoreFeatures}</div>
          <div className="mt-1 text-xl font-bold text-sky-300 tm-mono">{features.length}</div>
        </div>
      </section>

      <GlossaryFilterBar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        labelCount={labels.length}
        featureCount={features.length}
        searchInput={searchInput}
        onSearchChange={setSearchInput}
        selectedCategory={selectedCategory}
        onCategoryChange={setSelectedCategory}
        selectedSeverity={selectedSeverity}
        onSeverityChange={setSelectedSeverity}
        selectedFeatureGroup={selectedFeatureGroup}
        onFeatureGroupChange={setSelectedFeatureGroup}
        hasActiveFilter={hasActiveFilter}
        onReset={resetGlossaryFilters}
        t={t}
      />

      {errorMsg ? (
        <div className="rounded-xl bg-rose-500/15 border border-rose-500/35 px-4 py-3 text-xs text-rose-200">
          {errorMsg}
        </div>
      ) : null}

      {loading ? (
        <div className="tm-panel py-16 text-center text-sm text-slate-400">{t.common.loading}</div>
      ) : activeTab === GlossaryTabMode.LABELS ? (
        labels.length === 0 ? (
          <div className="tm-panel py-16 text-center text-sm text-slate-400">{t.common.noData}</div>
        ) : (
          <section className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {labels.map((item) => (
              <LabelGlossaryCard key={item.label} item={item} locale={locale} t={t} />
            ))}
          </section>
        )
      ) : features.length === 0 ? (
        <div className="tm-panel py-16 text-center text-sm text-slate-400">{t.common.noData}</div>
      ) : (
        <section className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          {features.map((item) => (
            <FeatureGlossaryCard key={item.name} item={item} locale={locale} t={t} />
          ))}
        </section>
      )}
    </div>
  );
}
