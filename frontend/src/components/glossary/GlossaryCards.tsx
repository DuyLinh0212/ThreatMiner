"use client";

import React from "react";
import { LocaleCode, TranslationBundle } from "@/lib/i18n";
import { formatIntegerCount, getTrafficBadgeClass } from "@/lib/formatters";
import {
  AttackCategory,
  FeatureGroup,
  GlossaryFeatureItem,
  GlossaryLabelItem,
  GlossaryTabMode,
  SeverityLevel,
} from "@/types/threatminer";
import {
  AlertBeaconIcon,
  LayersStackIcon,
  SearchFieldIcon,
  VerifiedCheckIcon,
} from "@/components/icons/ThreatIcons";

export function getSeverityBadgeStyle(severity: SeverityLevel): string {
  switch (severity) {
    case SeverityLevel.CRITICAL:
      return "bg-rose-500/20 text-rose-200 border-rose-500/40";
    case SeverityLevel.HIGH:
      return "bg-amber-500/20 text-amber-200 border-amber-500/40";
    case SeverityLevel.MEDIUM:
      return "bg-sky-500/20 text-sky-200 border-sky-500/40";
    default:
      return "bg-emerald-500/20 text-emerald-200 border-emerald-500/40";
  }
}

export function getSeverityLabelText(severity: SeverityLevel, t: TranslationBundle): string {
  switch (severity) {
    case SeverityLevel.CRITICAL:
      return t.glossary.sevCritical;
    case SeverityLevel.HIGH:
      return t.glossary.sevHigh;
    case SeverityLevel.MEDIUM:
      return t.glossary.sevMedium;
    default:
      return t.glossary.sevNormal;
  }
}

export function getCategoryLabelText(category: AttackCategory, t: TranslationBundle): string {
  const map: Record<AttackCategory, string> = {
    [AttackCategory.NORMAL]: t.glossary.catNormal,
    [AttackCategory.DOS]: t.glossary.catDos,
    [AttackCategory.DDOS]: t.glossary.catDdos,
    [AttackCategory.BRUTE_FORCE]: t.glossary.catBruteForce,
    [AttackCategory.WEB_ATTACK]: t.glossary.catWebAttack,
    [AttackCategory.BOTNET]: t.glossary.catBotnet,
    [AttackCategory.INFILTRATION]: t.glossary.catInfiltration,
  };
  return map[category] ?? category;
}

export function getFeatureGroupLabelText(group: FeatureGroup, t: TranslationBundle): string {
  const map: Record<FeatureGroup, string> = {
    [FeatureGroup.PROTOCOL_PORT]: t.glossary.grpProtocolPort,
    [FeatureGroup.FLOW_TIMING]: t.glossary.grpFlowTiming,
    [FeatureGroup.TRAFFIC_RATE]: t.glossary.grpTrafficRate,
    [FeatureGroup.PAYLOAD_VOLUME]: t.glossary.grpPayloadVolume,
    [FeatureGroup.TCP_FLAGS]: t.glossary.grpTcpFlags,
  };
  return map[group] ?? group;
}

function formatCompactStatValue(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${(val / 1_000).toFixed(1)}K`;
  if (Number.isInteger(val)) return String(val);
  return val.toFixed(abs < 1 ? 4 : 2);
}

export function LabelGlossaryCard({
  item,
  locale,
  t,
}: {
  item: GlossaryLabelItem;
  locale: LocaleCode;
  t: TranslationBundle;
}) {
  const copy = locale === "vi" ? item.vi : item.en;
  const barWidth = Math.min(100, Math.max(2, item.percentage * 3.2));

  return (
    <article className="tm-panel-interactive p-5 flex flex-col justify-between gap-4">
      <div className="space-y-3.5">
        <div className="flex flex-wrap items-start justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2 min-w-0">
            <span
              className={`px-2.5 py-1 rounded-lg border text-xs font-semibold tm-mono whitespace-nowrap ${getTrafficBadgeClass(
                item.label
              )}`}
            >
              {item.label}
            </span>
            <span
              className={`px-2 py-0.5 rounded-md border text-[11px] font-medium whitespace-nowrap ${getSeverityBadgeStyle(
                item.severity
              )}`}
            >
              {getSeverityLabelText(item.severity, t)}
            </span>
            <span className="px-2 py-0.5 rounded-md bg-slate-800/80 border border-[#243456] text-[11px] text-slate-300 whitespace-nowrap">
              {getCategoryLabelText(item.category, t)}
            </span>
          </div>

          <div className="text-right shrink-0">
            <div className="text-xs font-semibold text-slate-100 tm-mono">
              {formatIntegerCount(item.record_count)} {t.common.flows}
            </div>
            <div className="text-[11px] text-indigo-300 tm-mono">
              {item.percentage.toFixed(2)}%
            </div>
          </div>
        </div>

        <div>
          <h3 className="text-[15px] font-semibold text-white leading-snug">{copy.title}</h3>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-300">{copy.summary}</p>
        </div>

        <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-sky-300">
            <AlertBeaconIcon className="w-3.5 h-3.5 shrink-0" />
            <span>{t.glossary.sectionSignature}</span>
          </div>
          <p className="text-xs leading-relaxed text-slate-200">{copy.signature}</p>
        </div>

        <div className="rounded-xl bg-emerald-500/8 border border-emerald-500/20 p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-300">
            <VerifiedCheckIcon className="w-3.5 h-3.5 shrink-0" />
            <span>{t.glossary.sectionMitigation}</span>
          </div>
          <p className="text-xs leading-relaxed text-slate-200">{copy.mitigation}</p>
        </div>
      </div>

      <div className="pt-3 border-t border-[#1C2845] space-y-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-slate-400 mr-1">{t.glossary.sectionPorts}:</span>
          {item.common_ports.map((port) => (
            <span
              key={port}
              className="px-2 py-0.5 rounded-md bg-[#111930] border border-[#253559] text-[11px] text-slate-200 tm-mono"
            >
              {port}
            </span>
          ))}
        </div>
        <div className="w-full h-1.5 rounded-full bg-[#0B1121] overflow-hidden">
          <div
            className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-sky-400"
            style={{ width: `${barWidth}%` }}
          />
        </div>
      </div>
    </article>
  );
}

export function FeatureGlossaryCard({
  item,
  locale,
  t,
}: {
  item: GlossaryFeatureItem;
  locale: LocaleCode;
  t: TranslationBundle;
}) {
  const copy = locale === "vi" ? item.vi : item.en;

  return (
    <article className="tm-panel-interactive p-5 flex flex-col justify-between gap-4">
      <div className="space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 min-w-0">
            <span className="px-2.5 py-1 rounded-lg bg-indigo-500/15 border border-indigo-400/35 text-xs font-semibold text-indigo-200 tm-mono">
              {item.name}
            </span>
            <span className="px-2 py-0.5 rounded-md bg-slate-800/80 border border-[#243456] text-[11px] text-slate-300">
              {getFeatureGroupLabelText(item.group, t)}
            </span>
          </div>
          {item.unit ? (
            <span className="px-2 py-0.5 rounded-md bg-sky-500/15 border border-sky-400/30 text-[11px] font-medium text-sky-200 tm-mono">
              {item.unit}
            </span>
          ) : null}
        </div>

        <div>
          <h3 className="text-[15px] font-semibold text-white leading-snug">{copy.title}</h3>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-300">{copy.description}</p>
        </div>

        <div className="rounded-xl bg-[#0B1121] border border-[#1E2B48] p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-indigo-300">
            <LayersStackIcon className="w-3.5 h-3.5 shrink-0" />
            <span>{t.glossary.sectionDetectionRole}</span>
          </div>
          <p className="text-xs leading-relaxed text-slate-200">{copy.detection_role}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-3 border-t border-[#1C2845]">
        <div className="rounded-lg bg-[#0B1121] border border-[#1C2845] px-2.5 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">{t.glossary.statMin}</div>
          <div className="mt-0.5 text-xs font-semibold text-slate-100 tm-mono">
            {formatCompactStatValue(item.min_value)}
          </div>
        </div>
        <div className="rounded-lg bg-[#0B1121] border border-[#1C2845] px-2.5 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">
            {t.glossary.statMedian}
          </div>
          <div className="mt-0.5 text-xs font-semibold text-sky-300 tm-mono">
            {formatCompactStatValue(item.median_value)}
          </div>
        </div>
        <div className="rounded-lg bg-[#0B1121] border border-[#1C2845] px-2.5 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">{t.glossary.statMax}</div>
          <div className="mt-0.5 text-xs font-semibold text-slate-100 tm-mono">
            {formatCompactStatValue(item.max_value)}
          </div>
        </div>
        <div className="rounded-lg bg-[#0B1121] border border-[#1C2845] px-2.5 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-400">
            {t.glossary.statDistinct}
          </div>
          <div className="mt-0.5 text-xs font-semibold text-indigo-300 tm-mono">
            {item.distinct_count !== null ? formatIntegerCount(item.distinct_count) : "—"}
          </div>
        </div>
      </div>
    </article>
  );
}

interface GlossaryFilterBarProps {
  activeTab: GlossaryTabMode;
  onTabChange: (tab: GlossaryTabMode) => void;
  labelCount: number;
  featureCount: number;
  searchInput: string;
  onSearchChange: (val: string) => void;
  selectedCategory: AttackCategory | "";
  onCategoryChange: (val: AttackCategory | "") => void;
  selectedSeverity: SeverityLevel | "";
  onSeverityChange: (val: SeverityLevel | "") => void;
  selectedFeatureGroup: FeatureGroup | "";
  onFeatureGroupChange: (val: FeatureGroup | "") => void;
  hasActiveFilter: boolean;
  onReset: () => void;
  t: TranslationBundle;
}

export function GlossaryFilterBar(props: GlossaryFilterBarProps) {
  const { activeTab, t } = props;
  return (
    <section className="tm-panel p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
      <div className="inline-flex items-center p-1 rounded-xl bg-[#0B1121] border border-[#1E2B48] w-fit">
        <button
          type="button"
          onClick={() => props.onTabChange(GlossaryTabMode.LABELS)}
          className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
            activeTab === GlossaryTabMode.LABELS
              ? "bg-indigo-500/25 text-white border border-indigo-400/40"
              : "text-slate-400 hover:text-slate-200 border border-transparent"
          }`}
        >
          {t.glossary.tabLabels} ({props.labelCount})
        </button>
        <button
          type="button"
          onClick={() => props.onTabChange(GlossaryTabMode.FEATURES)}
          className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
            activeTab === GlossaryTabMode.FEATURES
              ? "bg-indigo-500/25 text-white border border-indigo-400/40"
              : "text-slate-400 hover:text-slate-200 border border-transparent"
          }`}
        >
          {t.glossary.tabFeatures} ({props.featureCount})
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2.5 flex-1 lg:justify-end">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <SearchFieldIcon className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={props.searchInput}
            onChange={(e) => props.onSearchChange(e.target.value)}
            placeholder={t.glossary.searchPlaceholder}
            className="tm-input w-full pl-9 pr-3 py-2 text-xs"
          />
        </div>

        {activeTab === GlossaryTabMode.LABELS ? (
          <>
            <select
              value={props.selectedCategory}
              onChange={(e) => props.onCategoryChange(e.target.value as AttackCategory | "")}
              aria-label={t.glossary.filterCategory}
              className="tm-input px-3 py-2 text-xs"
            >
              <option value="">
                {t.glossary.filterCategory}: {t.common.all}
              </option>
              {Object.values(AttackCategory).map((cat) => (
                <option key={cat} value={cat}>
                  {getCategoryLabelText(cat, t)}
                </option>
              ))}
            </select>

            <select
              value={props.selectedSeverity}
              onChange={(e) => props.onSeverityChange(e.target.value as SeverityLevel | "")}
              aria-label={t.glossary.filterSeverity}
              className="tm-input px-3 py-2 text-xs"
            >
              <option value="">
                {t.glossary.filterSeverity}: {t.common.all}
              </option>
              {Object.values(SeverityLevel).map((sev) => (
                <option key={sev} value={sev}>
                  {getSeverityLabelText(sev, t)}
                </option>
              ))}
            </select>
          </>
        ) : (
          <select
            value={props.selectedFeatureGroup}
            onChange={(e) => props.onFeatureGroupChange(e.target.value as FeatureGroup | "")}
            aria-label={t.glossary.filterFeatureGroup}
            className="tm-input px-3 py-2 text-xs"
          >
            <option value="">
              {t.glossary.filterFeatureGroup}: {t.common.all}
            </option>
            {Object.values(FeatureGroup).map((grp) => (
              <option key={grp} value={grp}>
                {getFeatureGroupLabelText(grp, t)}
              </option>
            ))}
          </select>
        )}

        {props.hasActiveFilter ? (
          <button
            type="button"
            onClick={props.onReset}
            className="tm-btn-secondary px-3 py-2 text-xs cursor-pointer"
          >
            {t.common.reset}
          </button>
        ) : null}
      </div>
    </section>
  );
}
