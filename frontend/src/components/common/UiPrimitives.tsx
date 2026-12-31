"use client";

import React from "react";
import { useLanguage } from "@/context/LanguageContext";

export function EmptyStatePanel({
  message,
  action,
}: {
  message?: string;
  action?: React.ReactNode;
}) {
  const { t } = useLanguage();
  return (
    <div className="tm-panel p-10 flex flex-col items-center justify-center text-center gap-3">
      <div className="w-11 h-11 rounded-2xl bg-indigo-500/10 border border-indigo-400/25 flex items-center justify-center">
        <span className="w-2.5 h-2.5 rounded-full bg-indigo-400/80" />
      </div>
      <div className="text-sm font-medium text-slate-300">{message || t.common.noData}</div>
      {action ? <div className="mt-1">{action}</div> : null}
    </div>
  );
}

export function KpiMetricCard({
  label,
  value,
  subtext,
  accent = "indigo",
  icon,
}: {
  label: string;
  value: string;
  subtext?: string;
  accent?: "indigo" | "cyan" | "emerald" | "amber" | "rose";
  icon?: React.ReactNode;
}) {
  const accentRing = {
    indigo: "border-t-indigo-500/80 text-indigo-300 bg-indigo-500/10",
    cyan: "border-t-sky-400/80 text-sky-300 bg-sky-500/10",
    emerald: "border-t-emerald-400/80 text-emerald-300 bg-emerald-500/10",
    amber: "border-t-amber-400/80 text-amber-300 bg-amber-500/10",
    rose: "border-t-rose-500/80 text-rose-300 bg-rose-500/10",
  }[accent];

  const [borderTop, iconText, iconBg] = accentRing.split(" ");

  return (
    <div className={`tm-panel p-4 border-t-2 ${borderTop}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="text-xs font-medium text-slate-400">{label}</div>
        {icon ? (
          <div className={`w-8 h-8 rounded-lg ${iconBg} ${iconText} flex items-center justify-center shrink-0`}>
            {icon}
          </div>
        ) : null}
      </div>
      <div className="mt-2.5 text-2xl font-bold text-white tm-mono tracking-tight">{value}</div>
      {subtext ? <div className="mt-1 text-xs text-slate-400 truncate">{subtext}</div> : null}
    </div>
  );
}
