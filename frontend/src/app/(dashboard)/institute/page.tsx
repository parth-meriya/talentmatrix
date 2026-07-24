"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import WeakSkillClusters from "@/components/WeakSkillClusters";

export default function InstituteDashboard() {
  const { token } = useAuth();
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const data = await api.getInstituteAnalytics();
      setAnalytics(data);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchAnalytics();
    }
  }, [token]);

  if (loading) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="h-28 bg-slate-800 rounded" />
          <div className="h-28 bg-slate-800 rounded" />
          <div className="h-28 bg-slate-800 rounded" />
        </div>
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-rose-500/10 border border-rose-500/20 text-rose-300 p-4 rounded-xl">
        Error: {error}
      </div>
    );
  }

  // Calculate highest bucket to map graph scales
  const distributions = analytics?.cgpa_distribution || {};
  const maxBucketVal = Math.max(...(Object.values(distributions) as number[]), 1);

  return (
    <div className="space-y-8 pb-12">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/60 border border-slate-800 p-6 rounded-3xl">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">{analytics?.institute_name || "Institute Dashboard"}</h1>
          <p className="text-slate-400 text-xs mt-1">Institutional placement metrics, candidate verification, and branch dashboards.</p>
        </div>
        <div className="bg-slate-950 border border-emerald-500/30 px-4 py-2.5 rounded-2xl flex items-center gap-3 shrink-0">
          <div>
            <span className="text-[10px] text-emerald-400 uppercase font-bold tracking-wider block">🏫 Student Join Code</span>
            <span className="font-mono text-white text-base font-extrabold">{analytics?.institute_code || "INST-101"}</span>
          </div>
          <button
            onClick={() => {
              const code = analytics?.institute_code || "INST-101";
              navigator.clipboard.writeText(code);
              alert(`Institute Join Code '${code}' copied to clipboard! Share this code with students to automatically link their accounts.`);
            }}
            className="px-3 py-1.5 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 text-xs font-bold transition-all cursor-pointer"
          >
            📋 Copy Code
          </button>
        </div>
      </div>

      {/* Analytics Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/5 rounded-full blur-xl" />
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Total Enrolled</span>
          <p className="text-3xl font-extrabold text-white mt-2">{analytics?.total_students || 0}</p>
          <span className="text-[10px] text-emerald-400 font-semibold block mt-1">✔ Active Campus Profiles</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-24 h-24 bg-teal-500/5 rounded-full blur-xl" />
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Placement Exams</span>
          <p className="text-3xl font-extrabold text-white mt-2">{analytics?.total_assessments || 0}</p>
          <span className="text-[10px] text-teal-400 font-semibold block mt-1">⚙ Active Mock Assessments</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/5 rounded-full blur-xl" />
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Average CGPA Standing</span>
          <p className="text-3xl font-extrabold text-emerald-400 mt-2">{analytics?.average_cgpa || 0.0}</p>
          <span className="text-[10px] text-slate-500 block mt-1">Out of 10.0 Scale Limit</span>
        </div>

      </div>

      {/* Main Grid: CGPA Distribution & Live Weak Skill Clusters */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* CGPA Distribution Chart */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <h2 className="text-lg font-bold text-white mb-6">CGPA Distribution Overview</h2>
          
          <div className="space-y-4">
            {Object.entries(distributions).map(([bucket, count]: any) => {
              const percentage = (count / maxBucketVal) * 100;
              return (
                <div key={bucket} className="space-y-2">
                  <div className="flex justify-between text-xs font-semibold text-slate-300">
                    <span>{bucket}</span>
                    <span className="text-emerald-400 font-bold">{count} Students</span>
                  </div>
                  <div className="h-6 w-full bg-slate-950 rounded-lg overflow-hidden border border-slate-800 flex items-center">
                    <div
                      style={{ width: `${Math.max(percentage, 3)}%` }}
                      className="h-full bg-gradient-to-r from-emerald-500 to-teal-500 transition-all duration-1000 shadow-lg"
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Live Weak Skill Clusters Component */}
        <WeakSkillClusters clusters={analytics?.weak_skill_clusters} />
      </div>

      {/* Branch-Wise Student Analytics Section */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <span>🏛️ Active Branch-Wise Student Dashboard</span>
            </h2>
            <p className="text-xs text-slate-400">
              Only displaying branches with active candidate registrations ({analytics?.branch_wise_analytics?.length || 0} Active Branches)
            </p>
          </div>
          <span className="text-xs bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 px-3 py-1 rounded-full font-bold">
            Live Database Data
          </span>
        </div>

        {(!analytics?.branch_wise_analytics || analytics.branch_wise_analytics.length === 0) ? (
          <div className="p-8 text-center bg-slate-950/80 border border-slate-800/80 rounded-2xl space-y-2">
            <span className="text-3xl block">📂</span>
            <h3 className="text-sm font-bold text-white">No Active Branches Available</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">
              Branches without registered students are automatically hidden. Import candidates in <strong className="text-emerald-400">Manage Students</strong> to activate branch analytics.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {analytics.branch_wise_analytics.map((ba: any, idx: number) => (
              <div key={idx} className="bg-slate-950 border border-slate-800 p-5 rounded-2xl space-y-3 hover:border-emerald-500/40 transition-all">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-sm font-bold text-white">{ba.branch}</h3>
                    <span className="text-[11px] text-emerald-400 font-bold font-mono">
                      {ba.total_students} {ba.total_students === 1 ? "Student" : "Students"} Enrolled
                    </span>
                  </div>
                  <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 font-mono font-bold">
                    {ba.readiness_rate} Ready
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800/60 text-xs">
                  <div>
                    <span className="text-[10px] text-slate-500 block uppercase font-bold">Avg CGPA</span>
                    <span className="font-mono text-white font-bold">{ba.average_cgpa}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block uppercase font-bold">Avg Skills</span>
                    <span className="font-mono text-purple-400 font-bold">{ba.avg_skills}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
