"use client";

import React from "react";
import { Opportunity, getAllDeadlinesIcsUrl, getOpportunityIcsUrl } from "@/services/api";
import { generateGoogleCalendarUrl } from "@/services/calendar";
import { Clock, ExternalLink, Download, CalendarPlus, AlertTriangle } from "lucide-react";

interface DeadlinesViewProps {
  opportunities: Opportunity[];
}

export function DeadlinesView({ opportunities }: DeadlinesViewProps) {
  const nowMs = Date.now();
  const withDeadlines = opportunities
    .filter((o) => o.application_deadline && o.status === "open")
    .sort(
      (a, b) =>
        new Date(a.application_deadline!).getTime() -
        new Date(b.application_deadline!).getTime()
    );

  const getDaysLeft = (dateStr: string) => {
    const diffMs = new Date(dateStr).getTime() - nowMs;
    return Math.ceil(diffMs / (1000 * 60 * 60 * 24));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] font-bold text-[#635BDB] bg-[#EEEDFD] px-2 py-0.5 rounded border border-[#635BDB]/20">
              [SCHEDULE::CHRONOLOGICAL]
            </span>
            <span className="font-mono text-[11px] text-slate-500">
              {withDeadlines.length} active deadlines
            </span>
          </div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight mt-1">Deadline Tracker</h2>
          <p className="text-sm text-slate-600 mt-1">
            Chronological schedule of application cutoffs for scholarships, internships, and grants. Start Bonafide / Mentor docs 5-7 days ahead.
          </p>
        </div>

        {/* Global Export Button */}
        <div className="flex items-center gap-2">
          <a
            href={getAllDeadlinesIcsUrl()}
            download="antigravity-all-deadlines.ics"
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-300 text-slate-800 hover:bg-slate-50 font-semibold text-xs transition shadow-sm"
            title="Download all deadlines into Apple Calendar / Google Calendar / Outlook"
          >
            <Download className="w-4 h-4 text-[#635BDB]" />
            <span>Export All (.ICS)</span>
          </a>
        </div>
      </div>

      {/* Mobile Cards Layout (< md) */}
      <div className="space-y-3 md:hidden">
        {withDeadlines.map((opp) => {
          const daysLeft = getDaysLeft(opp.application_deadline!);
          const isUrgent = daysLeft <= 14;
          return (
            <div
              key={opp.id}
              className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm space-y-3"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-[#EEEDFD] text-[#635BDB] uppercase">
                  {opp.category.replace("_", " ")}
                </span>
                <span
                  className={`inline-flex items-center gap-1 font-mono font-bold px-2.5 py-0.5 rounded-md text-[11px] ${
                    isUrgent
                      ? "bg-rose-50 text-rose-700 border border-rose-200"
                      : "bg-amber-50 text-amber-800 border border-amber-200"
                  }`}
                >
                  <Clock className="w-3 h-3" />
                  {daysLeft > 0 ? `${daysLeft}d left` : "Ending today"}
                </span>
              </div>

              <div>
                <h3 className="font-bold text-sm text-slate-900">{opp.title}</h3>
                <p className="text-xs text-slate-500 mt-0.5">{opp.provider}</p>
                <p className="text-xs text-[#635BDB] font-mono font-semibold mt-1">
                  {opp.benefit_summary || `₹${opp.benefit_amount?.toLocaleString()}`}
                </p>
              </div>

              {daysLeft <= 7 && (
                <div className="flex items-center gap-1.5 text-[11px] font-mono text-rose-700 bg-rose-50 border border-rose-200 rounded-xl px-2.5 py-1.5">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                  <span>Prep Bonafide & upload docs before final rush</span>
                </div>
              )}

              <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs font-mono">
                <span className="text-slate-600">
                  {new Date(opp.application_deadline!).toLocaleDateString(undefined, {
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                  })}
                </span>
                <div className="flex items-center gap-1.5">
                  <a
                    href={generateGoogleCalendarUrl(
                      opp.title,
                      opp.application_deadline!,
                      opp.description,
                      opp.official_url,
                      opp.provider
                    )}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-1.5 rounded-lg bg-slate-100 text-slate-700"
                    title="Add to Google Calendar"
                  >
                    <CalendarPlus className="w-3.5 h-3.5 text-amber-600" />
                  </a>
                  <a
                    href={getOpportunityIcsUrl(opp.id)}
                    download={`deadline-${opp.id}.ics`}
                    className="p-1.5 rounded-lg bg-slate-100 text-slate-700"
                    title="Download .ICS"
                  >
                    <Download className="w-3.5 h-3.5 text-slate-600" />
                  </a>
                  <a
                    href={opp.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#635BDB] text-white font-bold"
                  >
                    <span>[APPLY]</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Desktop Table Layout (md+) */}
      <div className="hidden md:block bg-white border border-slate-200/90 rounded-2xl overflow-hidden shadow-[0_2px_12px_rgba(99,91,219,0.03)]">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#F8FAFC] text-slate-500 font-mono uppercase tracking-wider text-[10px] border-b border-slate-200">
            <tr>
              <th className="py-3 px-5 font-bold">// OPPORTUNITY</th>
              <th className="py-3 px-5 font-bold">PROVIDER</th>
              <th className="py-3 px-5 font-bold">CATEGORY</th>
              <th className="py-3 px-5 font-bold">CLOSING DATE</th>
              <th className="py-3 px-5 font-bold">COUNTDOWN</th>
              <th className="py-3 px-5 text-right font-bold">ACTION</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-800">
            {withDeadlines.map((opp) => {
              const daysLeft = getDaysLeft(opp.application_deadline!);
              const isUrgent = daysLeft <= 14;

              return (
                <tr key={opp.id} className="hover:bg-[#F8FAFC] transition-colors">
                  <td className="py-4 px-5 font-bold text-slate-900 max-w-xs">
                    <p className="truncate">{opp.title}</p>
                    <span className="text-[11px] text-[#635BDB] font-mono font-semibold">
                      {opp.benefit_summary || `₹${opp.benefit_amount?.toLocaleString()}`}
                    </span>
                  </td>
                  <td className="py-4 px-5 text-slate-600 font-medium">{opp.provider}</td>
                  <td className="py-4 px-5">
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-[#EEEDFD] text-[#635BDB] border border-[#635BDB]/20 uppercase">
                      {opp.category.replace("_", " ")}
                    </span>
                  </td>
                  <td className="py-4 px-5 font-mono text-slate-700">
                    {new Date(opp.application_deadline!).toLocaleDateString(undefined, {
                      month: "short",
                      day: "numeric",
                      year: "numeric",
                    })}
                  </td>
                  <td className="py-4 px-5">
                    <span
                      className={`inline-flex items-center gap-1 font-mono font-bold px-2.5 py-0.5 rounded-md text-[11px] ${
                        isUrgent
                          ? "bg-rose-50 text-rose-700 border border-rose-200"
                          : "bg-amber-50 text-amber-800 border border-amber-200"
                      }`}
                    >
                      <Clock className="w-3 h-3" />
                      {daysLeft > 0 ? `${daysLeft}d left` : "Ending today"}
                    </span>
                  </td>
                  <td className="py-4 px-5 text-right font-mono">
                    <div className="flex items-center justify-end gap-1.5">
                      <a
                        href={generateGoogleCalendarUrl(
                          opp.title,
                          opp.application_deadline!,
                          opp.description,
                          opp.official_url,
                          opp.provider
                        )}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-semibold transition"
                        title="Add to Google Calendar"
                      >
                        <CalendarPlus className="w-3 h-3 text-amber-600" />
                        <span className="hidden sm:inline">G-Cal</span>
                      </a>

                      <a
                        href={getOpportunityIcsUrl(opp.id)}
                        download={`deadline-${opp.id}.ics`}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-semibold transition"
                        title="Download .ICS file"
                      >
                        <Download className="w-3 h-3 text-slate-500" />
                        <span className="hidden sm:inline">.ICS</span>
                      </a>

                      <a
                        href={opp.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#635BDB] text-white hover:bg-[#5046CA] text-[11px] font-bold transition shadow-sm"
                      >
                        <span>[APPLY]</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
