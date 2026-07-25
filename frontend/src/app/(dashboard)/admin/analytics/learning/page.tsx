"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import WeakSkillClusters from "@/components/WeakSkillClusters";

export default function SuperAdminLearningAnalyticsPage() {
  const { token } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const res = await api.getAdminLearningAnalytics();
      setData(res);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchAnalytics();
    }
  }, [token]);

  if (loading && !data) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-12 bg-slate-800 rounded-2xl w-1/3" />
        <div className="h-64 bg-slate-800 rounded-3xl" />
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-indigo-900/60 via-slate-900/60 to-slate-900/60 border border-indigo-500/30 p-6 md:p-8 rounded-3xl flex justify-between items-center flex-wrap gap-4 shadow-2xl">
        <div>
          <div className="inline-flex items-center gap-2 bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 text-[10px] font-bold px-3 py-1 rounded-full mb-2 uppercase tracking-wider">
            ⚡ Super Admin Intelligence
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">Platform Learning Analytics</h1>
          <p className="text-slate-400 text-xs mt-1">Platform-wide skill growth trends, popular roadmaps, and verification score growth matrix.</p>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Total Learning Paths</span>
          <span className="text-3xl font-black text-white font-mono">{data?.platform_total_learning_paths || 0}</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Completed Paths</span>
          <span className="text-3xl font-black text-emerald-400 font-mono">{data?.platform_completed_learning_paths || 0}</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Platform Completion Rate</span>
          <span className="text-3xl font-black text-amber-400 font-mono">
            {data?.platform_total_learning_paths ? Math.round((data.platform_completed_learning_paths / data.platform_total_learning_paths) * 100) : 0}%
          </span>
        </div>
      </div>

      {/* Popular Skills & Verification Growth Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Popular Skills Table */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
            🔥 Popular Platform Skills & Completion Rates
          </h2>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold border-b border-slate-800">
                  <th className="py-3 px-4">Skill Category</th>
                  <th className="py-3 px-4">Active Learners</th>
                  <th className="py-3 px-4">Completion Rate</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data?.popular_skills?.map((ps: any, idx: number) => (
                  <tr key={idx} className="hover:bg-slate-800/30 font-medium transition-all text-slate-300">
                    <td className="py-3.5 px-4 font-bold text-white">{ps.skill}</td>
                    <td className="py-3.5 px-4 font-mono text-purple-400">{ps.learners}</td>
                    <td className="py-3.5 px-4">
                      <span className="bg-emerald-500/10 text-emerald-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-emerald-500/30 font-mono">
                        {ps.completion_rate}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Verification Score Growth Trends & Live Weak Skill Clusters */}
        <div className="space-y-6">
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-indigo-400 uppercase tracking-wider">
              📈 Platform Verification Score Growth
            </h2>

            <div className="bg-slate-950 border border-slate-800 p-5 rounded-2xl space-y-3">
              <div className="flex justify-between items-center text-xs">
                <span className="text-slate-400">30-Day Verification Score Avg Growth:</span>
                <strong className="text-emerald-400 font-mono text-sm">{data?.verification_growth?.["30_days_growth_avg"]}</strong>
              </div>

              <div className="flex justify-between items-center text-xs border-t border-slate-800/80 pt-3">
                <span className="text-slate-400">Top Growing Campus:</span>
                <strong className="text-white">{data?.verification_growth?.top_growing_institute}</strong>
              </div>
            </div>
          </div>

          <WeakSkillClusters clusters={data?.weak_skill_clusters} title="⚠️ Platform Weak Skill Clusters" />
        </div>
      </div>
    </div>
  );
}
