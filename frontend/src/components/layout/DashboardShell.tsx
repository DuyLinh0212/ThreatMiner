"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/context/LanguageContext";
import {
  BrandShieldIcon,
  CloseCrossIcon,
  DatasetNavIcon,
  DetectionNavIcon,
  EvaluationNavIcon,
  GlobeLangIcon,
  GlossaryNavIcon,
  MenuRailIcon,
  MiningNavIcon,
  OverviewNavIcon,
  ReportsNavIcon,
} from "@/components/icons/ThreatIcons";

interface NavEntry {
  href: string;
  key: keyof ReturnType<typeof useLanguage>["t"]["nav"];
  icon: (props: { className?: string }) => React.JSX.Element;
}

const NAV_ITEMS: NavEntry[] = [
  { href: "/", key: "overview", icon: OverviewNavIcon },
  { href: "/datasets", key: "datasets", icon: DatasetNavIcon },
  { href: "/glossary", key: "glossary", icon: GlossaryNavIcon },
  { href: "/mining", key: "mining", icon: MiningNavIcon },
  { href: "/evaluation", key: "evaluation", icon: EvaluationNavIcon },
  { href: "/detection", key: "detection", icon: DetectionNavIcon },
  { href: "/reports", key: "reports", icon: ReportsNavIcon },
];

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { locale, toggleLocale, t } = useLanguage();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isRouteActive = (href: string): boolean => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href);
  };

  const activeNav = NAV_ITEMS.find((item) => isRouteActive(item.href)) ?? NAV_ITEMS[0];

  const renderSidebarLinks = (onNavigate?: () => void) => (
    <nav className="flex-1 px-3 py-4 space-y-1.5" aria-label="Primary Navigation">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        const active = isRouteActive(item.href);
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={`group flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
              active
                ? "bg-gradient-to-r from-indigo-500/25 via-violet-500/15 to-transparent text-white border border-indigo-400/35 shadow-[0_0_20px_-8px_rgba(99,102,241,0.9)]"
                : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent"
            }`}
          >
            <Icon
              className={`w-[19px] h-[19px] shrink-0 transition-colors ${
                active ? "text-indigo-400" : "text-slate-500 group-hover:text-slate-300"
              }`}
            />
            <span className="truncate">{t.nav[item.key]}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen flex bg-[#080C17] text-slate-100">
      <aside className="hidden lg:flex lg:flex-col lg:w-[244px] lg:fixed lg:inset-y-0 bg-[#0C1222] border-r border-[#1E2B48] z-30">
        <div className="h-16 px-5 flex items-center gap-3 border-b border-[#1E2B48]">
          <BrandShieldIcon className="w-8 h-8 shrink-0" />
          <div className="min-w-0">
            <div className="text-[15px] font-bold tracking-tight text-white leading-tight">
              {t.brandName}
            </div>
            <div className="text-[11px] font-medium text-indigo-300/80 tracking-wide">
              {t.brandTag}
            </div>
          </div>
        </div>

        {renderSidebarLinks()}

        <div className="p-4 border-t border-[#1E2B48]">
          <div className="rounded-xl bg-[#0F172A]/90 border border-[#1E2B48] px-3.5 py-3">
            <div className="flex items-center gap-2 text-xs font-medium text-emerald-400">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>{t.common.systemOperational}</span>
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400 tm-mono">
              <span>Polars · FP-Growth</span>
              <span>PostgreSQL 18</span>
            </div>
          </div>
        </div>
      </aside>

      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-xs"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative w-64 max-w-[80vw] bg-[#0C1222] border-r border-[#1E2B48] flex flex-col z-10">
            <div className="h-16 px-5 flex items-center justify-between border-b border-[#1E2B48]">
              <div className="flex items-center gap-2.5">
                <BrandShieldIcon className="w-7 h-7" />
                <span className="font-bold text-white">{t.brandName}</span>
              </div>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
                aria-label={t.common.close}
              >
                <CloseCrossIcon className="w-4 h-4" />
              </button>
            </div>
            {renderSidebarLinks(() => setMobileMenuOpen(false))}
          </aside>
        </div>
      )}

      <div className="flex-1 lg:pl-[244px] flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-14 bg-[#0A1020]/90 backdrop-blur-md border-b border-[#1E2B48] px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-300 hover:bg-slate-800"
              aria-label="Menu"
            >
              <MenuRailIcon className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100 truncate">
              <span className="w-2 h-2 rounded-full bg-indigo-400" />
              <span>{t.nav[activeNav.key]}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 px-3 py-1 rounded-lg bg-[#11182B] border border-[#1E2B48] text-xs text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-sky-400" />
              <span className="tm-mono">BCCC-CSE-CIC-IDS2018</span>
            </div>
            <button
              type="button"
              onClick={toggleLocale}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#11182B] hover:bg-[#17213A] border border-[#233254] text-xs font-semibold text-slate-200 transition-colors cursor-pointer"
            >
              <GlobeLangIcon className="w-3.5 h-3.5 text-indigo-400" />
              <span>{locale === "vi" ? "VI" : "EN"}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 tm-grid-bg p-4 lg:p-6">
          <div className="max-w-[1440px] mx-auto">{children}</div>
        </main>
      </div>
    </div>
  );
}
