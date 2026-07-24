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
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">{analytics?.institute_name || "Institute Dashboard"}</h1>
        <p className="text-slate-400 text-sm mt-1">Institutional metrics and placement eligibility statistics.</p>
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
    </div>
  );
}
