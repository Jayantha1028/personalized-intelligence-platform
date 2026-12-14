"use client";

import React, { useState, useMemo, useRef, useEffect } from "react";
import { UserProfile, AuthUser, Article, Opportunity, Source } from "@/services/api";
import { NavTab } from "@/components/Sidebar";
import {
  Search,
  MapPin,
  GraduationCap,
  RefreshCw,
  Bell,
  ChevronDown,
  Sparkles,
  Newspaper,
  Award,
  Radio,
  X,
} from "lucide-react";

interface HeaderProps {
  profile?: UserProfile | null;
  authUser?: AuthUser | null;
  onRefresh?: () => void;
  isRefreshing?: boolean;
  unreadNotificationsCount?: number;
  onToggleNotifications?: () => void;
  onOpenAuthModal?: (tab?: "signin" | "register") => void;
  onOpenAccountModal?: () => void;
  news?: Article[];
  opportunities?: Opportunity[];
  sources?: Source[];
  onNavigate?: (tab: NavTab) => void;
}

export function Header({
  profile,
  authUser,
  onRefresh,
  isRefreshing = false,
  unreadNotificationsCount = 0,
  onToggleNotifications,
  onOpenAuthModal,
  onOpenAccountModal,
  news = [],
  opportunities = [],
  sources = [],
  onNavigate,
}: HeaderProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const searchRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
        setSearchOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q || q.length < 2) return null;

    const matchedOpps = opportunities
      .filter(
        (o) =>
          o.title.toLowerCase().includes(q) ||
          o.provider.toLowerCase().includes(q) ||
          o.description.toLowerCase().includes(q)
      )
      .slice(0, 4);

    const matchedNews = news
      .filter(
        (a) =>
          a.title.toLowerCase().includes(q) ||
          a.topic.toLowerCase().includes(q) ||
          (a.source_name || "").toLowerCase().includes(q)
      )
      .slice(0, 4);

    const matchedSources = sources
      .filter((s) => s.name.toLowerCase().includes(q) || s.region.toLowerCase().includes(q))
      .slice(0, 3);

    return { matchedOpps, matchedNews, matchedSources };
  }, [searchQuery, news, opportunities, sources]);

  const displayName = profile?.full_name || authUser?.full_name || "Alex Sharma";
  const role = profile?.role || authUser?.role || "STUDENT";
  const initials = displayName
    .split(" ")
    .map((n) => n[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="h-16 border-b border-slate-200/80 bg-white/85 backdrop-blur-md px-3 sm:px-8 flex items-center justify-between sticky top-0 z-30 shadow-[0_1px_8px_rgba(99,91,219,0.03)]">
      {/* Mobile Brand Mark */}
      <div className="flex md:hidden items-center gap-2 mr-2 shrink-0">
        <div className="w-8 h-8 rounded-lg bg-[#635BDB] flex items-center justify-center text-white shadow-sm shadow-[#635BDB]/30">
          <Sparkles className="w-4 h-4 text-white" />
        </div>
        <span className="hidden sm:inline font-bold text-sm text-slate-900 tracking-tight">Antigravity</span>
      </div>

      {/* Live Global Search Bar with Instant Command Results */}
      <div ref={searchRef} className="relative flex items-center gap-3 flex-1 max-w-lg min-w-0">
        <div className="relative w-full">
          <div className="absolute left-3 top-1/2 -translate-y-1/2 flex items-center gap-1.5 pointer-events-none text-slate-400">
            <Search className="w-3.5 h-3.5 text-slate-400" />
            <span className="font-mono text-[10px] text-[#635BDB] font-semibold">&gt;</span>
          </div>
          <input
            type="text"
            value={searchQuery}
            onFocus={() => setSearchOpen(true)}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setSearchOpen(true);
            }}
            placeholder="Search news, schemes, scholarships..."
            className="w-full bg-[#F1F4FA] border border-slate-200 rounded-xl pl-11 pr-8 py-2 text-xs text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-[#635BDB] focus:bg-white focus:ring-2 focus:ring-[#635BDB]/10 transition-all font-sans"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => {
                setSearchQuery("");
                setSearchOpen(false);
              }}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Floating Results Dropdown */}
        {searchOpen && searchResults && (
          <div className="fixed sm:absolute left-3 right-3 sm:left-0 sm:right-0 top-16 sm:top-full sm:mt-2 bg-white border border-slate-200 rounded-2xl shadow-2xl p-3 space-y-3 z-50 max-h-[70vh] overflow-y-auto">
            {searchResults.matchedOpps.length === 0 &&
            searchResults.matchedNews.length === 0 &&
            searchResults.matchedSources.length === 0 ? (
              <div className="py-6 text-center text-xs font-mono text-slate-400">
                [NO_RESULTS_FOR::&quot;{searchQuery}&quot;]
              </div>
            ) : (
              <>
                {searchResults.matchedOpps.length > 0 && (
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] font-bold text-[#635BDB] uppercase px-2">
                      // OPPORTUNITIES ({searchResults.matchedOpps.length})
                    </span>
                    {searchResults.matchedOpps.map((o) => (
                      <button
                        key={o.id}
                        type="button"
                        onClick={() => {
                          onNavigate?.("opportunities");
                          setSearchOpen(false);
                        }}
                        className="w-full flex items-center justify-between gap-2 p-2 rounded-xl hover:bg-[#EEEDFD]/60 text-left transition"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <Award className="w-3.5 h-3.5 text-[#0E5B44] shrink-0" />
                          <div className="truncate">
                            <p className="text-xs font-semibold text-slate-900 truncate">{o.title}</p>
                            <p className="text-[10px] text-slate-500 truncate">{o.provider}</p>
                          </div>
                        </div>
                        <span className="font-mono text-[10px] font-bold text-[#0E5B44] bg-[#E8F8F2] px-1.5 py-0.5 rounded shrink-0">
                          {o.win_probability ? `${o.win_probability}%` : o.match_status}
                        </span>
                      </button>
                    ))}
                  </div>
                )}

                {searchResults.matchedNews.length > 0 && (
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] font-bold text-[#635BDB] uppercase px-2">
                      // NEWS INTELLIGENCE ({searchResults.matchedNews.length})
                    </span>
                    {searchResults.matchedNews.map((a) => (
                      <button
                        key={a.id}
                        type="button"
                        onClick={() => {
                          onNavigate?.("news");
                          setSearchOpen(false);
                        }}
                        className="w-full flex items-center justify-between gap-2 p-2 rounded-xl hover:bg-[#EEEDFD]/60 text-left transition"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <Newspaper className="w-3.5 h-3.5 text-[#635BDB] shrink-0" />
                          <div className="truncate">
                            <p className="text-xs font-semibold text-slate-900 truncate">{a.title}</p>
                            <p className="text-[10px] text-slate-500 truncate">{a.topic} &bull; {a.source_name}</p>
                          </div>
                        </div>
                      </button>
                    ))}
                  </div>
                )}

                {searchResults.matchedSources.length > 0 && (
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] font-bold text-[#635BDB] uppercase px-2">
                      // VERIFIED SOURCES ({searchResults.matchedSources.length})
                    </span>
                    {searchResults.matchedSources.map((s) => (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => {
                          onNavigate?.("sources");
                          setSearchOpen(false);
                        }}
                        className="w-full flex items-center gap-2 p-2 rounded-xl hover:bg-[#EEEDFD]/60 text-left transition"
                      >
                        <Radio className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                        <span className="text-xs font-medium text-slate-800 truncate">{s.name}</span>
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>

      {/* Header Actions */}
      <div className="flex items-center gap-1.5 sm:gap-3 ml-2 shrink-0">
        {onRefresh && (
          <button
            onClick={onRefresh}
            disabled={isRefreshing}
            className="flex items-center gap-1.5 text-xs font-mono font-medium text-slate-600 hover:text-[#635BDB] transition-colors px-2 sm:px-3 py-1.5 rounded-lg border border-slate-200 hover:border-[#635BDB]/30 bg-white hover:bg-[#EEEDFD]/50 shadow-sm"
            title="Refresh feeds and matches"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? "animate-spin text-[#635BDB]" : "text-slate-500"}`} />
            <span className="hidden sm:inline">[SYNC]</span>
          </button>
        )}

        {/* Notifications Bell */}
        {onToggleNotifications && (
          <button
            onClick={onToggleNotifications}
            className="relative p-2 text-slate-500 hover:text-[#635BDB] transition-colors rounded-xl border border-slate-200 hover:border-[#635BDB]/30 bg-white shadow-sm"
            title="Alerts and notifications"
          >
            <Bell className="w-4 h-4" />
            {unreadNotificationsCount > 0 && (
              <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-[#8BDCC0] ring-2 ring-white animate-pulse"></span>
            )}
          </button>
        )}

        {/* Guest or Authenticated Menu */}
        {profile || authUser ? (
          <div className="flex items-center gap-2 pl-1.5 sm:pl-3 border-l border-slate-200">
            <button
              onClick={onOpenAccountModal}
              className="flex items-center gap-2 sm:gap-3 p-1 sm:p-1.5 sm:px-2.5 rounded-xl bg-white hover:bg-[#F8FAFC] border border-slate-200 hover:border-[#635BDB]/40 transition text-left group shadow-sm"
              title="Click to view Account Details & Switch Persona"
            >
              <div className="text-right hidden sm:block">
                <div className="flex items-center justify-end gap-1.5">
                  <p className="text-xs font-semibold text-slate-800 group-hover:text-[#635BDB] transition-colors">
                    {displayName}
                  </p>
                  <span className="text-[9px] font-mono font-bold px-1.5 py-0.2 rounded bg-[#EEEDFD] border border-[#635BDB]/30 text-[#635BDB]">
                    {role}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-[11px] text-slate-500 mt-0.5">
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3 h-3 text-[#635BDB]" />
                    {profile?.state || "Karnataka"}
                  </span>
                  <span>&bull;</span>
                  <span className="flex items-center gap-1 text-slate-500">
                    <GraduationCap className="w-3 h-3 text-slate-400" />
                    Yr {profile?.academic_year || 3} {profile?.course_or_degree?.split(" ")[0]}
                  </span>
                </div>
              </div>

              <div className="relative">
                <div className="w-9 h-9 rounded-xl bg-[#635BDB] text-white font-mono font-bold text-xs flex items-center justify-center ring-2 ring-[#635BDB]/20 shadow-sm shadow-[#635BDB]/20">
                  {initials}
                </div>
                <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-[#8BDCC0] ring-2 ring-white"></span>
              </div>

              <ChevronDown className="w-3.5 h-3.5 text-slate-400 group-hover:text-[#635BDB] transition" />
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2 pl-3 border-l border-slate-200">
            <button
              onClick={() => onOpenAuthModal?.("signin")}
              className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-slate-600 hover:text-slate-900 hover:bg-[#F1F4FA] transition"
            >
              Sign In
            </button>
            <button
              onClick={() => onOpenAuthModal?.("register")}
              className="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-[#635BDB] hover:bg-[#5046CA] text-white transition shadow-sm shadow-[#635BDB]/30"
            >
              Register
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
