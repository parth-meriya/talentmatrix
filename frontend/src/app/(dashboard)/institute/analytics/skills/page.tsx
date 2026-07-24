"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function InstituteSkillsAnalyticsPage() {
  const { token } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const res = await api.getInstituteSkillsAnalytics();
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

  const hasStudents = data && data.total_students > 0 && data.department_heatmap?.length > 0;

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-teal-900/60 via-slate-900/60 to-slate-900/60 border border-teal-500/30 p-6 md:p-8 rounded-3xl flex justify-between items-center flex-wrap gap-4 shadow-2xl">
        <div>
          <div className="inline-flex items-center gap-2 bg-teal-500/10 border border-teal-500/30 text-teal-300 text-[10px] font-bold px-3 py-1 rounded-full mb-2 uppercase tracking-wider">
            📊 Institute Skill & Learning Analytics
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">Department Skill Heatmap</h1>
          <p className="text-slate-400 text-xs mt-1">Multi-tenant department skill matrices, weak skill clusters, and learning completion metrics.</p>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-6">
        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Total Students</span>
          <span className="text-3xl font-black text-white font-mono">{data?.total_students || 0}</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Total Verified Skills</span>
          <span className="text-3xl font-black text-emerald-400 font-mono">{data?.total_skills_count || 0}</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Active Roadmaps</span>
          <span className="text-3xl font-black text-purple-400 font-mono">{data?.active_roadmaps_count || 0}</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-3xl shadow-xl">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Lessons Completed</span>
          <span className="text-3xl font-black text-amber-400 font-mono">{data?.completed_lessons_count || 0}</span>
        </div>
      </div>

      {/* Department Heatmap Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Department Skill Heatmap Table */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
            🏛️ Department Skill Heatmap
          </h2>

          {!hasStudents ? (
            <div className="p-8 text-center bg-slate-950/80 border border-slate-800/80 rounded-2xl space-y-2">
              <span className="text-3xl block">🚫</span>
              <h3 className="text-sm font-bold text-white">No Students Registered</h3>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">
                No students or branches found in database. Register candidates or import student CSV in <strong className="text-emerald-400">Manage Students</strong> to view real-time skill heatmaps.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-slate-950 text-slate-400 uppercase font-bold border-b border-slate-800">
                    <th className="py-3 px-4">Department / Branch</th>
                    <th className="py-3 px-4">Students</th>
                    <th className="py-3 px-4">Avg Skills</th>
                    <th className="py-3 px-4">Readiness Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {data?.department_heatmap?.map((dh: any, idx: number) => (
                    <tr key={idx} className="hover:bg-slate-800/30 font-medium transition-all text-slate-300">
                      <td className="py-3.5 px-4 font-bold text-white">{dh.department}</td>
                      <td className="py-3.5 px-4 font-mono">{dh.students}</td>
                      <td className="py-3.5 px-4 font-mono text-purple-400">{dh.avg_skills}</td>
                      <td className="py-3.5 px-4">
                        <span className="bg-emerald-500/10 text-emerald-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-emerald-500/30 font-mono">
                          {dh.readiness_rate}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Weak Skill Clusters */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
          <h2 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-2">
            ⚠️ Weak Skill Clusters Across Batches
          </h2>

          {(!data?.weak_skill_clusters || data.weak_skill_clusters.length === 0) ? (
            <div className="p-8 text-center bg-slate-950/80 border border-slate-800/80 rounded-2xl space-y-2">
              <span className="text-3xl block">💡</span>
              <h3 className="text-sm font-bold text-white">No Skill Gap Clusters Detected</h3>
              <p className="text-xs text-slate-400">
                Skill gap clusters will automatically generate here when candidate profile diagnostics run.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {data?.weak_skill_clusters?.map((ws: any, idx: number) => (
                <div key={idx} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl flex items-center justify-between">
                  <div>
                    <h3 className="text-xs font-bold text-white">{ws.skill}</h3>
                    <span className="text-[10px] text-slate-500">Category: {ws.category}</span>
                  </div>

                  <div className="text-right">
                    <span className="text-xs font-bold text-amber-400 font-mono block">{ws.affected_students_pct}</span>
                    <span className="text-[9px] text-slate-500">Affected Candidates</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
