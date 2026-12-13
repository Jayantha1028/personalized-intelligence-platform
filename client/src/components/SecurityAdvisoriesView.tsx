"use client";

import React, { useState, useEffect } from "react";
import {
  SecurityAdvisoriesResponse,
  SecurityAdvisory,
  fetchSecurityAdvisories,
} from "@/services/api";
import {
  ShieldAlert,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Search,
  ShieldCheck,
  Server,
  Zap,
} from "lucide-react";

export function SecurityAdvisoriesView() {
  const [data, setData] = useState<SecurityAdvisoriesResponse | null>(null);
  const [severityFilter, setSeverityFilter] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);

  const loadAdvisories = async () => {
    setLoading(true);
    try {
      const res = await fetchSecurityAdvisories(
        severityFilter !== "All" ? severityFilter : undefined,
        searchQuery || undefined
      );
      setData(res);
    } catch (err) {
      console.error("Failed to load security advisories", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdvisories();
  }, [severityFilter]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadAdvisories();
  };

  const severities = ["All", "CRITICAL", "HIGH", "MEDIUM"];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <span className="font-mono text-[11px] font-bold text-[#635BDB] bg-[#EEEDFD] px-2 py-0.5 rounded border border-[#635BDB]/20">
            [CVE_RADAR::DEVSECOPS]
          </span>
        </div>
        <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5 mt-1">
          <ShieldAlert className="w-6 h-6 text-rose-600" />
          <span>Developer Security Advisories & CVE Radar</span>
        </h2>
        <p className="text-sm text-slate-600 mt-1">
          Offline-capable container base image CVEs, dependency remediation notes, and CIS Kubernetes hardening signatures.
        </p>
      </div>

      {/* Summary Stat Cards */}
      {data && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-sm">
            <span className="text-[11px] font-mono uppercase text-slate-400 font-bold block">Total Tracked</span>
            <span className="text-2xl font-bold font-mono text-slate-900 mt-1 block">
              {data.summary.total_tracked}
            </span>
          </div>

          <div className="bg-rose-50/80 border border-rose-200 rounded-2xl p-4 shadow-sm">
            <span className="text-[11px] font-mono uppercase text-rose-700 font-bold block">Critical Severity</span>
            <span className="text-2xl font-bold font-mono text-rose-600 mt-1 block">
              {data.summary.critical_count}
            </span>
          </div>

          <div className="bg-orange-50/80 border border-orange-200 rounded-2xl p-4 shadow-sm">
            <span className="text-[11px] font-mono uppercase text-orange-700 font-bold block">High Severity</span>
            <span className="text-2xl font-bold font-mono text-orange-600 mt-1 block">
              {data.summary.high_count}
            </span>
          </div>

          <div className="bg-amber-50/80 border border-amber-200 rounded-2xl p-4 shadow-sm">
            <span className="text-[11px] font-mono uppercase text-amber-800 font-bold block">Medium Severity</span>
            <span className="text-2xl font-bold font-mono text-amber-700 mt-1 block">
              {data.summary.medium_count}
            </span>
          </div>
        </div>
      )}

      {/* Filters & Search Row */}
      <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
        <div className="flex items-center gap-2 flex-wrap">
          {severities.map((sev) => (
            <button
              key={sev}
              onClick={() => setSeverityFilter(sev)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-mono font-bold transition-all ${
                severityFilter === sev
                  ? sev === "CRITICAL"
                    ? "bg-rose-600 text-white shadow-sm"
                    : sev === "HIGH"
                    ? "bg-orange-600 text-white shadow-sm"
                    : "bg-[#635BDB] text-white shadow-sm"
                  : "bg-white text-slate-600 hover:text-slate-900 border border-slate-200"
              }`}
            >
              {sev}
            </button>
          ))}
        </div>

        <form onSubmit={handleSearch} className="flex items-center gap-2 w-full sm:w-auto">
          <div className="relative flex-1 sm:w-64">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter by CVE or package..."
              className="w-full bg-white border border-slate-200 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-[#635BDB]"
            />
          </div>
          <button
            type="submit"
            className="px-3.5 py-1.5 rounded-xl bg-[#635BDB] hover:bg-[#5046CA] text-xs text-white font-mono font-bold transition-colors"
          >
            Filter
          </button>
        </form>
      </div>

      {/* Advisories Grid */}
      <div className="space-y-4">
        {loading ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center text-slate-500 text-xs font-mono">
            [LOADING_VULNERABILITY_FEEDS...]
          </div>
        ) : !data || data.advisories.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center text-slate-500 text-xs font-mono">
            [NO_MATCHING_ADVISORIES]
          </div>
        ) : (
          data.advisories.map((adv) => {
            const isCrit = adv.severity === "CRITICAL";
            const isHigh = adv.severity === "HIGH";

            return (
              <div
                key={`${adv.cve_id}-${adv.target_image}-${adv.package}`}
                className="bg-white border border-slate-200/90 rounded-2xl p-5 hover:border-[#635BDB]/40 transition-all space-y-3 shadow-[0_2px_12px_rgba(99,91,219,0.03)]"
              >
                {/* Card Header */}
                <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2.5 py-0.5 rounded text-[11px] font-mono font-bold tracking-wider ${
                        isCrit
                          ? "bg-rose-50 text-rose-700 border border-rose-200"
                          : isHigh
                          ? "bg-orange-50 text-orange-700 border border-orange-200"
                          : "bg-amber-50 text-amber-800 border border-amber-200"
                      }`}
                    >
                      {adv.severity}
                    </span>

                    <span className="font-mono font-bold text-slate-900">
                      {adv.cve_id}
                    </span>

                    <span className="text-slate-300">&bull;</span>
                    <span className="text-slate-600">Package: <strong className="text-slate-900 font-mono">{adv.package}</strong></span>
                  </div>

                  <div className="flex items-center gap-3">
                    <span className="font-mono text-xs text-[#635BDB] bg-[#EEEDFD] px-2 py-0.5 rounded border border-[#635BDB]/20 font-bold">
                      CVSS {adv.cvss.toFixed(1)} / 10.0
                    </span>

                    <span className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-500">
                      <Server className="w-3 h-3 text-slate-400" />
                      <span>{adv.target_image}</span>
                    </span>
                  </div>
                </div>

                {/* Description */}
                <p className="text-xs text-slate-600 leading-relaxed">
                  {adv.description}
                </p>

                {/* Remediation Box */}
                {(adv.remediation || adv.fixed_in) && (
                  <div className="bg-[#E8F8F2] border border-[#8BDCC0]/60 rounded-xl p-3 text-xs flex items-start gap-2.5">
                    <Zap className="w-4 h-4 text-[#0E5B44] shrink-0 mt-0.5" />
                    <div className="space-y-0.5">
                      <span className="font-mono font-bold text-[#0E5B44]">[REMEDIATION_GUIDANCE]:</span>
                      <p className="text-slate-800">
                        {adv.remediation || `Upgrade ${adv.package} to version >= ${adv.fixed_in}`}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
