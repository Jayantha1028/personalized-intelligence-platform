"use client";

import React, { useState, useMemo, useEffect } from "react";
import {
  Opportunity,
  ApplicationItem,
  ChanceOptimizerResponse,
  trackApplication,
  boostProfileSkills,
  getOpportunityIcsUrl,
} from "@/services/api";
import { CircularIntelligenceModal } from "@/components/CircularIntelligenceModal";
import { ApplicationKitModal } from "@/components/ApplicationKitModal";
import { generateGoogleCalendarUrl } from "@/services/calendar";
import { NavTab } from "@/components/Sidebar";
import {
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ExternalLink,
  ShieldCheck,
  Calendar,
  Building,
  ListChecks,
  FileText,
  Sparkles,
  Download,
  CalendarPlus,
  TrendingUp,
  Zap,
  Rocket,
  ArrowUpDown,
} from "lucide-react";

interface OpportunitiesViewProps {
  opportunities: Opportunity[];
  applications?: ApplicationItem[];
  chanceData?: ChanceOptimizerResponse | null;
  onRefresh?: () => void;
  onNavigate?: (tab: NavTab) => void;
}

type SortMode = "best_odds" | "highest_value" | "deadline";

export function OpportunitiesView({
  opportunities,
  applications = [],
  chanceData,
  onRefresh,
  onNavigate,
}: OpportunitiesViewProps) {
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [selectedMatch, setSelectedMatch] = useState<string>("All");
  const [sortMode, setSortMode] = useState<SortMode>("best_odds");
  const [trackedIds, setTrackedIds] = useState<Set<number>>(new Set());
  const [trackingId, setTrackingId] = useState<number | null>(null);
  const [boostingSkills, setBoostingSkills] = useState<boolean>(false);
  const [boostToast, setBoostToast] = useState<string | null>(null);
  const [circularModalOpen, setCircularModalOpen] = useState<boolean>(false);
  const [selectedDraftOpp, setSelectedDraftOpp] = useState<Opportunity | null>(null);

  useEffect(() => {
    const ids = new Set<number>(applications.map((a) => a.opportunity_id));
    setTrackedIds(ids);
  }, [applications]);

  const handleTrack = async (oppId: number) => {
    if (trackedIds.has(oppId) || trackingId === oppId) return;
    setTrackingId(oppId);
    try {
      await trackApplication(oppId, "interested");
      setTrackedIds((prev) => new Set(prev).add(oppId));
      onRefresh?.();
    } catch (err) {
      console.error("Failed to track application", err);
    } finally {
      setTrackingId(null);
    }
  };

  const handleBoostSkills = async (skills: string[]) => {
    if (!skills.length || boostingSkills) return;
    setBoostingSkills(true);
    try {
      const res = await boostProfileSkills(skills);
      const count = (res.added_skills || []).length;
      setBoostToast(
        count > 0
          ? `Added ${count} target skill(s) (${res.added_skills.join(", ")}) and recalculated all match probabilities!`
          : "All recommended skills are already in your profile!"
      );
      onRefresh?.();
      setTimeout(() => setBoostToast(null), 5000);
    } catch (err) {
      console.error("Failed to boost skills", err);
    } finally {
      setBoostingSkills(false);
    }
  };

  const categories = [
    { id: "All", label: "All Opportunities" },
    { id: "scholarship", label: "Scholarships" },
    { id: "government_scheme", label: "Government Schemes" },
    { id: "company_offer", label: "Company Offers & Credits" },
    { id: "career", label: "Career & Internships" },
  ];

  const matchOptions = ["All", "MATCHED", "POTENTIALLY_ELIGIBLE"];

  const filtered = useMemo(() => {
    const tierOrder: Record<string, number> = {
      MATCHED: 3,
      POTENTIALLY_ELIGIBLE: 2,
      UNKNOWN: 1,
      NOT_ELIGIBLE: 0,
    };

    return opportunities
      .filter((opp) => {
        const matchesCat =
          selectedCategory === "All" || opp.category === selectedCategory;
        const matchesMatch =
          selectedMatch === "All" || opp.match_status === selectedMatch;
        return matchesCat && matchesMatch;
      })
      .sort((a, b) => {
        if (sortMode === "highest_value") {
          return (b.benefit_amount || 0) - (a.benefit_amount || 0);
        }
        if (sortMode === "deadline") {
          const da = a.application_deadline ? new Date(a.application_deadline).getTime() : Number.MAX_SAFE_INTEGER;
          const db = b.application_deadline ? new Date(b.application_deadline).getTime() : Number.MAX_SAFE_INTEGER;
          return da - db;
        }
        // best_odds default
        const tierDiff = (tierOrder[b.match_status] || 0) - (tierOrder[a.match_status] || 0);
        if (tierDiff !== 0) return tierDiff;
        const probDiff = (b.win_probability || 0) - (a.win_probability || 0);
        if (probDiff !== 0) return probDiff;
        return b.fit_score - a.fit_score;
      });
  }, [opportunities, selectedCategory, selectedMatch, sortMode]);

  const formatINR = (amount: number) => {
    if (amount >= 100000) return `₹${(amount / 100000).toFixed(1)}L`;
    if (amount >= 1000) return `₹${Math.round(amount / 1000)}k`;
    return `₹${amount}`;
  };

  return (
    <div className="space-y-6">
      {/* View Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] font-bold text-[#635BDB] bg-[#EEEDFD] px-2 py-0.5 rounded border border-[#635BDB]/20">
              [DETERMINISTIC_RULES::GROUNDED]
            </span>
          </div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight mt-1">
            Opportunity & Benefit Intelligence
          </h2>
          <p className="text-sm text-slate-600 mt-1">
            Verified scholarships, Karnataka state grants, cloud developer packs, and research fellowships ranked by win odds.
          </p>
        </div>

        <button
          onClick={() => setCircularModalOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white hover:bg-[#EEEDFD]/50 border border-slate-200 hover:border-[#635BDB]/40 text-[#635BDB] font-mono font-semibold text-xs shadow-sm transition-all shrink-0"
        >
          <FileText className="w-4 h-4 text-[#635BDB]" />
          <span>[ANALYZE_CIRCULAR]</span>
        </button>
      </div>

      {/* Chance Maximizer & Profile Boost Simulator Banner */}
      {chanceData && (
        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-[0_2px_12px_rgba(99,91,219,0.04)] space-y-4">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-slate-100 pb-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] font-bold px-2 py-0.5 rounded bg-[#E8F8F2] text-[#0E5B44] border border-[#8BDCC0]/60">
                  <Rocket className="w-3 h-3" />
                  [CHANCE_MAXIMIZER::SIMULATOR]
                </span>
                <span className="font-mono text-xs text-slate-500">
                  {chanceData.matched_count} matched &bull; {chanceData.potential_count} unlockable
                </span>
              </div>
              <h3 className="text-base font-bold text-slate-900">
                Maximize Your Selection Odds & Unlocked Benefit Pool
              </h3>
            </div>

            <div className="flex flex-wrap items-center gap-3 font-mono">
              <div className="px-3.5 py-2 rounded-xl bg-[#EEEDFD] border border-[#635BDB]/20">
                <span className="text-[10px] text-[#635BDB] font-bold block uppercase">Unlocked Value</span>
                <span className="text-base font-bold text-slate-900">{formatINR(chanceData.unlocked_benefit_inr)}</span>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-amber-50 border border-amber-200">
                <span className="text-[10px] text-amber-800 font-bold block uppercase">Potential +</span>
                <span className="text-base font-bold text-amber-900">{formatINR(chanceData.potential_unlockable_inr)}</span>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-[#E8F8F2] border border-[#8BDCC0]/60">
                <span className="text-[10px] text-[#0E5B44] font-bold block uppercase">Avg Win Odds</span>
                <span className="text-base font-bold text-[#0E5B44]">{chanceData.average_win_probability}%</span>
              </div>
            </div>
          </div>

          {boostToast && (
            <div className="px-4 py-2.5 rounded-xl bg-[#E8F8F2] border border-[#8BDCC0] text-xs font-mono text-[#0E5B44] font-semibold">
              ✓ {boostToast}
            </div>
          )}

          {/* Actionable What-If Boosters */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {chanceData.profile_boosters.slice(0, 3).map((b) => (
              <div
                key={b.id}
                className={`p-3.5 rounded-xl border flex flex-col justify-between gap-2.5 ${
                  b.completed
                    ? "bg-[#E8F8F2]/50 border-[#8BDCC0]/60"
                    : "bg-[#F8FAFC] border-slate-200"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-slate-900">{b.title}</span>
                    <Zap className={`w-3.5 h-3.5 shrink-0 ${b.completed ? "text-[#0E5B44]" : "text-[#635BDB]"}`} />
                  </div>
                  <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">{b.description}</p>
                </div>

                {b.recommended_skills && b.recommended_skills.length > 0 ? (
                  <button
                    onClick={() => handleBoostSkills(b.recommended_skills!)}
                    disabled={boostingSkills}
                    className="w-full py-1.5 px-3 rounded-lg bg-[#635BDB] hover:bg-[#5046CA] text-white font-mono font-bold text-[11px] transition shadow-xs disabled:opacity-50"
                  >
                    {boostingSkills ? "[APPLYING_SKILLS...]" : `[+ ADD ${b.recommended_skills.length} TARGET SKILLS]`}
                  </button>
                ) : (
                  <button
                    onClick={() => onNavigate?.((b.action_tab as NavTab) || "profile")}
                    className={`w-full py-1.5 px-3 rounded-lg font-mono font-bold text-[11px] transition border ${
                      b.completed
                        ? "bg-white text-[#0E5B44] border-[#8BDCC0]"
                        : "bg-white hover:bg-[#EEEDFD] text-[#635BDB] border-[#635BDB]/30"
                    }`}
                  >
                    {b.action_label} &rarr;
                  </button>
                )}
              </div>
            ))}
          </div>

          {chanceData.high_demand_skills.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] font-mono">
              <span className="text-slate-500 font-bold">Highest-Leverage Missing Skills:</span>
              {chanceData.high_demand_skills.map((hs) => (
                <button
                  key={hs.skill}
                  onClick={() => handleBoostSkills([hs.skill])}
                  disabled={boostingSkills}
                  className="px-2.5 py-1 rounded-lg bg-[#EEEDFD]/70 hover:bg-[#635BDB] text-[#635BDB] hover:text-white border border-[#635BDB]/20 transition font-semibold"
                  title={`Adds ${hs.skill} to your profile (+${hs.opportunities_unlocked_or_boosted} boosted matches)`}
                >
                  + {hs.skill} ({hs.opportunities_unlocked_or_boosted} opps)
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Filter & Sort Row */}
      <div className="flex flex-col lg:flex-row gap-3 items-start lg:items-center justify-between">
        {/* Category chips */}
        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                selectedCategory === cat.id
                  ? "bg-[#635BDB] text-white shadow-sm shadow-[#635BDB]/25 font-bold"
                  : "bg-white text-slate-600 hover:text-slate-900 border border-slate-200 hover:border-slate-300"
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Sort Mode Selector */}
          <div className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-xl px-2.5 py-1 text-xs shadow-sm font-mono">
            <ArrowUpDown className="w-3.5 h-3.5 text-[#635BDB]" />
            <select
              value={sortMode}
              onChange={(e) => setSortMode(e.target.value as SortMode)}
              className="bg-transparent text-xs font-semibold text-slate-700 focus:outline-none py-0.5"
            >
              <option value="best_odds">Best Match &amp; Odds</option>
              <option value="highest_value">Highest ₹ Benefit</option>
              <option value="deadline">Soonest Deadline</option>
            </select>
          </div>

          {/* Match status selector */}
          <div className="flex items-center gap-1 bg-white border border-slate-200 rounded-xl p-1 text-xs shadow-sm font-mono">
            {matchOptions.map((m) => (
              <button
                key={m}
                onClick={() => setSelectedMatch(m)}
                className={`px-2.5 py-1 rounded-lg font-semibold transition-all ${
                  selectedMatch === m
                    ? "bg-[#635BDB] text-white shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {m === "All" ? "All" : m === "MATCHED" ? "[MATCHED]" : "[POTENTIAL]"}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Opportunity Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filtered.length === 0 ? (
          <div className="col-span-2 bg-white border border-slate-200/90 rounded-2xl p-12 text-center text-slate-500 shadow-sm font-mono text-sm">
            [NO_MATCHING_RECORDS_FOUND]
          </div>
        ) : (
          filtered.map((opp) => {
            const isMatched = opp.match_status === "MATCHED";
            const isPotential = opp.match_status === "POTENTIALLY_ELIGIBLE";

            return (
              <div
                key={opp.id}
                className="bg-white border border-slate-200/90 rounded-2xl p-6 hover:border-[#635BDB]/50 transition-all flex flex-col justify-between space-y-4 shadow-[0_2px_12px_rgba(99,91,219,0.03)]"
              >
                <div className="space-y-3.5">
                  {/* Top Bar: Match Pill + Win Probability + Verified */}
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`px-2.5 py-0.5 rounded text-[11px] font-mono font-bold uppercase tracking-wider ${
                          isMatched
                            ? "bg-[#8BDCC0]/30 text-[#0E5B44] border border-[#8BDCC0]/60"
                            : isPotential
                            ? "bg-amber-50 text-amber-800 border border-amber-300"
                            : "bg-slate-100 text-slate-700 border border-slate-200"
                        }`}
                      >
                        [{opp.match_status}::{(opp.fit_score * 100).toFixed(0)}%]
                      </span>

                      {opp.win_probability !== undefined && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-mono font-bold bg-[#EEEDFD] text-[#635BDB] border border-[#635BDB]/20">
                          <TrendingUp className="w-3 h-3" />
                          {opp.win_probability}% WIN ODDS
                        </span>
                      )}
                    </div>

                    <span className="inline-flex items-center gap-1 text-[11px] font-mono font-semibold text-[#0E5B44] bg-[#8BDCC0]/25 border border-[#8BDCC0]/50 px-2 py-0.5 rounded">
                      <ShieldCheck className="w-3.5 h-3.5 text-[#0E5B44]" />
                      {opp.competitiveness || "[VERIFIED]"}
                    </span>
                  </div>

                  {/* Title & Provider */}
                  <div>
                    <h3 className="text-base font-bold text-slate-900 leading-snug">
                      {opp.title}
                    </h3>
                    <div className="flex items-center gap-1.5 text-xs text-slate-500 mt-1 font-medium">
                      <Building className="w-3.5 h-3.5 text-slate-400" />
                      <span>{opp.provider}</span>
                      <span className="text-slate-300">&bull;</span>
                      <span className="text-slate-500 font-mono">{opp.region}</span>
                    </div>
                  </div>

                  {/* Benefit Summary Box */}
                  <div className="bg-[#F8FAFC] border border-slate-200/90 rounded-xl p-3.5">
                    <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 block mb-0.5">
                      Estimated Benefit Value
                    </span>
                    <span className="text-base font-bold text-[#635BDB] font-mono">
                      {opp.benefit_summary || `₹${opp.benefit_amount?.toLocaleString("en-IN")}`}
                    </span>
                    <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
                      {opp.description}
                    </p>
                  </div>

                  {/* Skill Fit Badges */}
                  {((opp.matching_skills && opp.matching_skills.length > 0) ||
                    (opp.missing_skills && opp.missing_skills.length > 0)) && (
                    <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] font-mono">
                      {opp.matching_skills?.map((sk) => (
                        <span
                          key={`match-${sk}`}
                          className="px-2 py-0.5 rounded bg-[#E8F8F2] text-[#0E5B44] border border-[#8BDCC0]/60 font-semibold"
                        >
                          ✓ {sk}
                        </span>
                      ))}
                      {opp.missing_skills?.slice(0, 3).map((sk) => (
                        <button
                          key={`miss-${sk}`}
                          type="button"
                          onClick={() => handleBoostSkills([sk])}
                          className="px-2 py-0.5 rounded bg-amber-50 hover:bg-[#635BDB] text-amber-800 hover:text-white border border-amber-200 transition font-semibold"
                          title="Click to add skill to your profile"
                        >
                          + {sk}
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Deterministic Criteria Breakdown */}
                  {opp.reasons && opp.reasons.length > 0 && (
                    <div className="space-y-1.5 text-xs">
                      <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-500 block">
                        // ELIGIBILITY_FIT_VERIFICATION
                      </span>
                      {opp.reasons.map((r, i) => (
                        <div
                          key={i}
                          className="flex items-start gap-2 text-slate-700 bg-[#F1F4FA] p-2.5 rounded-xl border border-slate-200/60"
                        >
                          {isMatched ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-[#0E5B44] shrink-0 mt-0.5" />
                          ) : (
                            <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                          )}
                          <span className="leading-relaxed">{r}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {opp.unlock_actions && opp.unlock_actions.length > 0 && (
                    <div className="bg-[#EEEDFD]/60 border border-[#635BDB]/20 rounded-xl p-2.5 text-[11px] text-[#4338CA] flex items-start gap-2 font-mono">
                      <Zap className="w-3.5 h-3.5 text-[#635BDB] shrink-0 mt-0.5" />
                      <span>[BOOST_TIP]: {opp.unlock_actions[0]}</span>
                    </div>
                  )}

                  {opp.missing_criteria && opp.missing_criteria.length > 0 && (
                    <div className="bg-amber-50 border border-amber-200 rounded-xl p-2.5 text-[11px] text-amber-800 flex items-start gap-2 font-mono">
                      <HelpCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                      <span>[NOTICE]: {opp.missing_criteria[0]}</span>
                    </div>
                  )}
                </div>

                {/* Footer Actions */}
                <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs font-mono">
                  <div className="flex items-center gap-1.5 text-slate-500">
                    <Calendar className="w-3.5 h-3.5 text-amber-600" />
                    <span>
                      {opp.application_deadline
                        ? `Closes ${new Date(opp.application_deadline).toLocaleDateString()}`
                        : "Ongoing"}
                    </span>
                  </div>

                  <div className="flex items-center gap-1.5 flex-wrap">
                    {/* AI Draft Application Kit */}
                    <button
                      onClick={() => setSelectedDraftOpp(opp)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-50 text-[#635BDB] border border-[#635BDB]/30 hover:bg-[#635BDB]/15 transition font-semibold text-xs shadow-sm"
                      title="Generate customized Statement of Purpose & Cold Email"
                    >
                      <Sparkles className="w-3.5 h-3.5 text-[#635BDB]" />
                      <span>[AI_DRAFT]</span>
                    </button>

                    {/* Google Calendar Sync & ICS */}
                    {opp.application_deadline && (
                      <div className="flex items-center gap-1">
                        <a
                          href={generateGoogleCalendarUrl(
                            opp.title,
                            opp.application_deadline,
                            opp.description,
                            opp.official_url,
                            opp.provider
                          )}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 px-2 py-1.5 rounded-xl bg-white text-slate-600 hover:text-slate-900 border border-slate-200 hover:bg-slate-50 transition text-xs shadow-sm"
                          title="Add deadline to Google Calendar"
                        >
                          <CalendarPlus className="w-3.5 h-3.5 text-amber-600" />
                          <span className="hidden sm:inline">G-Cal</span>
                        </a>
                        <a
                          href={getOpportunityIcsUrl(opp.id)}
                          download={`deadline-${opp.id}.ics`}
                          className="inline-flex items-center gap-1 px-2 py-1.5 rounded-xl bg-white text-slate-600 hover:text-slate-900 border border-slate-200 hover:bg-slate-50 transition text-xs shadow-sm"
                          title="Download .ICS for Apple / Outlook Calendar"
                        >
                          <Download className="w-3.5 h-3.5 text-slate-500" />
                          <span className="hidden sm:inline">.ICS</span>
                        </a>
                      </div>
                    )}

                    <button
                      onClick={() => handleTrack(opp.id)}
                      disabled={trackedIds.has(opp.id) || trackingId === opp.id}
                      title={trackedIds.has(opp.id) ? "Already tracking" : "Track this application"}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl font-semibold transition-colors text-xs ${
                        trackedIds.has(opp.id)
                          ? "bg-[#E8F8F2] text-[#0E5B44] border border-[#8BDCC0]/60 cursor-default"
                          : "bg-white text-slate-600 hover:text-slate-900 border border-slate-200 hover:bg-slate-50 shadow-sm"
                      }`}
                    >
                      <ListChecks className="w-3.5 h-3.5" />
                      <span>{trackedIds.has(opp.id) ? "[TRACKING]" : "[TRACK]"}</span>
                    </button>

                    <a
                      href={opp.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#635BDB] hover:bg-[#5046CA] text-white font-bold transition-colors shadow-sm shadow-[#635BDB]/25 text-xs font-mono"
                    >
                      <span>[APPLY_OFFICIAL]</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* AI Application Kit Modal */}
      {selectedDraftOpp && (
        <ApplicationKitModal
          opportunity={selectedDraftOpp}
          onClose={() => setSelectedDraftOpp(null)}
        />
      )}

      {/* Circular Intelligence Modal */}
      <CircularIntelligenceModal
        isOpen={circularModalOpen}
        onClose={() => setCircularModalOpen(false)}
        onOpportunityCreated={onRefresh}
      />
    </div>
  );
}
