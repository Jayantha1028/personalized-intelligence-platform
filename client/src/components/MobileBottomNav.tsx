"use client";

import React, { useState } from "react";
import { NavTab } from "@/components/Sidebar";
import {
  LayoutDashboard,
  Newspaper,
  Award,
  Calendar,
  Menu,
  X,
  Bookmark,
  CheckSquare,
  ShieldAlert,
  UserCheck,
  Radio,
} from "lucide-react";

interface MobileBottomNavProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  newsCount?: number;
  matchesCount?: number;
  deadlinesCount?: number;
  savedCount?: number;
}

export function MobileBottomNav({
  activeTab,
  onTabChange,
  newsCount = 0,
  matchesCount = 0,
  deadlinesCount = 0,
  savedCount = 0,
}: MobileBottomNavProps) {
  const [moreOpen, setMoreOpen] = useState(false);

  const primaryTabs = [
    {
      id: "overview" as NavTab,
      label: "Cockpit",
      icon: LayoutDashboard,
    },
    {
      id: "news" as NavTab,
      label: "News",
      icon: Newspaper,
      countBadge: newsCount > 0 ? newsCount : undefined,
      badgeColor: "bg-emerald-600",
    },
    {
      id: "opportunities" as NavTab,
      label: "Opps",
      icon: Award,
      countBadge: matchesCount > 0 ? matchesCount : undefined,
    },
    {
      id: "deadlines" as NavTab,
      label: "Deadlines",
      icon: Calendar,
      countBadge: deadlinesCount > 0 ? deadlinesCount : undefined,
    },
  ];

  const secondaryTabs: { id: NavTab; label: string; desc: string; icon: any; badge?: number }[] = [
    { id: "profile", label: "Profile & Eligibility", desc: "CGPA, skills & academic verification", icon: UserCheck },
    { id: "saved", label: "Applications & Saved", desc: "Tracked applications & bookmarks", icon: Bookmark, badge: savedCount },
    { id: "tasks", label: "Tech Blogs & Tasks", desc: "Action tasks & architecture reads", icon: CheckSquare },
    { id: "security", label: "Security & CVE Radar", desc: "Container CVEs & CIS benchmarks", icon: ShieldAlert },
    { id: "sources", label: "Source Health", desc: "Verified origins & sync monitor", icon: Radio },
  ];

  const isSecondaryActive = secondaryTabs.some((t) => t.id === activeTab);

  return (
    <>
      {moreOpen && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs md:hidden flex items-end"
          onClick={(e) => {
            if (e.target === e.currentTarget) setMoreOpen(false);
          }}
        >
          <div className="w-full bg-white rounded-t-3xl border-t border-slate-200 p-5 pb-8 shadow-2xl space-y-3 animate-in slide-in-from-bottom duration-200">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <span className="font-mono text-xs font-bold text-[#635BDB]">
                [NAVIGATION::MODULES]
              </span>
              <button
                onClick={() => setMoreOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2">
              {secondaryTabs.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onTabChange(item.id);
                      setMoreOpen(false);
                    }}
                    className={`w-full flex items-center justify-between p-3 rounded-2xl border text-left transition ${
                      active
                        ? "bg-[#EEEDFD] border-[#635BDB]/40 text-[#635BDB]"
                        : "bg-[#F8FAFC] border-slate-200/80 text-slate-800 hover:bg-slate-100"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${active ? "bg-[#635BDB] text-white" : "bg-white border border-slate-200 text-slate-600"}`}>
                        <Icon className="w-4 h-4" />
                      </div>
                      <div>
                        <p className="text-xs font-bold">{item.label}</p>
                        <p className="text-[11px] text-slate-500">{item.desc}</p>
                      </div>
                    </div>
                    {item.badge !== undefined && item.badge > 0 && (
                      <span className="px-2 py-0.5 rounded-full text-[11px] font-mono font-bold bg-[#635BDB] text-white">
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      <nav
        aria-label="Mobile Navigation Bar"
        className="fixed bottom-0 left-0 right-0 z-40 md:hidden bg-white/92 backdrop-blur-md border-t border-slate-200/90 shadow-[0_-4px_16px_rgba(0,0,0,0.04)] pb-[env(safe-area-inset-bottom,0px)]"
      >
        <div className="flex items-center justify-around h-15 px-2">
          {primaryTabs.map((tab) => {
            const isActive = activeTab === tab.id;
            const Icon = tab.icon;

            return (
              <button
                key={tab.id}
                onClick={() => {
                  setMoreOpen(false);
                  onTabChange(tab.id);
                }}
                className={`relative flex flex-col items-center justify-center flex-1 h-full py-1.5 transition-all duration-150 select-none ${
                  isActive
                    ? "text-[#635BDB] font-bold"
                    : "text-slate-500 hover:text-slate-800 font-medium"
                }`}
              >
                <div className="relative">
                  <Icon
                    className={`w-5 h-5 transition-transform duration-150 ${
                      isActive ? "scale-110" : ""
                    }`}
                  />

                  {tab.countBadge !== undefined && (
                    <span className={`absolute -top-1.5 -right-2 min-w-4 h-4 px-1 rounded-full text-[9px] font-mono font-bold ${tab.badgeColor || "bg-[#635BDB]"} text-white flex items-center justify-center shadow-xs`}>
                      {tab.countBadge}
                    </span>
                  )}
                </div>

                <span className="text-[10.5px] tracking-tight mt-1 font-sans">
                  {tab.label}
                </span>

                {isActive && (
                  <span className="absolute top-0 w-8 h-0.5 rounded-full bg-[#635BDB]" />
                )}
              </button>
            );
          })}

          <button
            onClick={() => setMoreOpen(!moreOpen)}
            className={`relative flex flex-col items-center justify-center flex-1 h-full py-1.5 transition-all duration-150 select-none ${
              isSecondaryActive || moreOpen
                ? "text-[#635BDB] font-bold"
                : "text-slate-500 hover:text-slate-800 font-medium"
            }`}
          >
            <div className="relative">
              <Menu className="w-5 h-5" />
              {savedCount > 0 && (
                <span className="absolute -top-1 -right-1.5 w-2 h-2 rounded-full bg-[#8BDCC0]" />
              )}
            </div>
            <span className="text-[10.5px] tracking-tight mt-1 font-sans">More</span>
            {(isSecondaryActive || moreOpen) && (
              <span className="absolute top-0 w-8 h-0.5 rounded-full bg-[#635BDB]" />
            )}
          </button>
        </div>
      </nav>
    </>
  );
}
