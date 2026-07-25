"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function RecruiterAIDashboardPage() {
  const { token } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      api.getCompanyAIDashboard()
        .then((res) => setData(res))
        .catch(console.error)
        .finally(() => setLoading(false));
    }
  }, [token]);

  if (loading || !data) {
    return (
      <div className="space-y-6 animate-pulse p-6">
        <div className="h-12 bg-slate-900 rounded-2xl w-1/3" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="h-32 bg-slate-900 rounded-3xl" />
          <div className="h-32 bg-slate-900 rounded-3xl" />
          <div className="h-32 bg-slate-900 rounded-3xl" />
          <div className="h-32 bg-slate-900 rounded-3xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <span className="text-[10px] uppercase font-bold text-teal-400 tracking-widest bg-teal-500/10 px-3 py-1 rounded-full border border-teal-500/20">
            MODULE 19 • COMPANY AI DASHBOARD
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            🤖 AI Hiring Intelligence Console: {data.company_name}
          </h1>
          <p className="text-xs text-slate-400 mt-1">Real-time candidate quality scores, pipeline health, department benchmarks & predictive placement forecasts.</p>
        </div>
      </div>

      {/* Metric Cards Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-gradient-to-br from-emerald-950/40 to-slate-900 border border-emerald-500/30 p-6 rounded-3xl shadow-xl">
          <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider">Hiring Health Score</span>
          <div className="text-3xl font-black text-white mt-2 flex items-baseline gap-2">
            <span>{data.hiring_health_score}</span>
            <span className="text-xs text-emerald-400 font-mono">/ 100</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-2">Status: <strong className="text-emerald-400">{data.hiring_pipeline_health}</strong></p>
        </div>

        <div className="bg-gradient-to-br from-teal-950/40 to-slate-900 border border-teal-500/30 p-6 rounded-3xl shadow-xl">
          <span className="text-xs font-bold text-teal-400 uppercase tracking-wider">Avg Candidate Quality</span>
          <div className="text-3xl font-black text-white mt-2 flex items-baseline gap-2">
            <span>{data.average_candidate_quality}%</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-2">Verified & Tested Candidate Pool</p>
        </div>

        <div className="bg-gradient-to-br from-purple-950/40 to-slate-900 border border-purple-500/30 p-6 rounded-3xl shadow-xl">
          <span className="text-xs font-bold text-purple-400 uppercase tracking-wider">Acceptance Rate</span>
          <div className="text-3xl font-black text-white mt-2">
            {data.acceptance_rate}%
          </div>
          <p className="text-[10px] text-slate-400 mt-2">Avg Time to Hire: {data.time_to_hire_days} Days</p>
        </div>

        <div className="bg-gradient-to-br from-amber-950/40 to-slate-900 border border-amber-500/30 p-6 rounded-3xl shadow-xl">
          <span className="text-xs font-bold text-amber-400 uppercase tracking-wider">Drop-off Rate</span>
          <div className="text-3xl font-black text-white mt-2">
            {data.candidate_drop_off_rate}%
          </div>
          <p className="text-[10px] text-slate-400 mt-2">Low Screening Drop-off Standing</p>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Column: Top Available Skills & Placement Forecast */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <span>🌟 Top Available Skills Across Campus Pool</span>
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              {data.top_skills_available?.map((sk: any, idx: number) => (
                <div key={idx} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl">
                  <p className="text-xs font-extrabold text-emerald-400">{sk.skill}</p>
                  <p className="text-[10px] text-slate-400 mt-1">{sk.candidates} Qualified Candidates</p>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider">📈 Department Benchmark Comparison</h3>
            <div className="space-y-3">
              {data.department_comparison?.map((dept: any, idx: number) => (
                <div key={idx} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium">
                    <span className="text-slate-300">{dept.department}</span>
                    <span className="text-emerald-400 font-bold">{dept.applicants} Applicants</span>
                  </div>
                  <div className="h-2 w-full bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                    <div className="h-full bg-gradient-to-r from-emerald-500 to-teal-500 rounded-full" style={{ width: `${Math.min(100, dept.applicants * 3)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: AI Suggestions & Placement Forecast */}
        <div className="space-y-6">
          <div className="bg-gradient-to-br from-purple-950/30 to-slate-900 border border-purple-500/30 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-purple-300 uppercase tracking-wider">💡 AI Hiring Insights & Suggestions</h3>
            <div className="space-y-3">
              {data.ai_suggestions?.map((sug: string, idx: number) => (
                <div key={idx} className="p-3 bg-slate-950/80 border border-purple-500/20 rounded-2xl text-xs text-slate-300">
                  {sug}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider">🎯 90-Day Placement Hiring Forecast</h3>
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-[10px] text-slate-400">30 Days</span>
                <p className="text-lg font-black text-emerald-400 mt-1">{data.placement_forecast?.next_30_days}</p>
              </div>
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-[10px] text-slate-400">60 Days</span>
                <p className="text-lg font-black text-teal-400 mt-1">{data.placement_forecast?.next_60_days}</p>
              </div>
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-[10px] text-slate-400">90 Days</span>
                <p className="text-lg font-black text-purple-400 mt-1">{data.placement_forecast?.next_90_days}</p>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
