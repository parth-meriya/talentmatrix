"use client";

import { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function RecruitmentAnalyticsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const analytics = await api.getRecruitmentAnalytics();
      setData(analytics);
    } catch (error) {
      console.error("Failed to fetch analytics", error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 space-y-6">
        <div className="h-12 w-64 bg-slate-900 rounded-lg animate-pulse mb-8"></div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-32 bg-slate-900 rounded-2xl animate-pulse border border-slate-800"></div>
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          <div className="h-96 bg-slate-900 rounded-2xl animate-pulse border border-slate-800"></div>
          <div className="h-96 bg-slate-900 rounded-2xl animate-pulse border border-slate-800"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto min-h-screen bg-slate-950">
      <div className="mb-8 relative inline-block">
        <h1 className="text-3xl font-bold text-white relative z-10">📈 Recruitment Analytics</h1>
        <div className="absolute bottom-1 left-0 w-full h-3 bg-emerald-500/20 -z-10 rounded-full"></div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {[
          { label: "Total Jobs", value: data?.total_jobs || 0, icon: "💼", color: "from-blue-500/20 to-blue-600/5", border: "border-blue-500/20" },
          { label: "Total Applications", value: data?.total_applications || 0, icon: "📄", color: "from-emerald-500/20 to-emerald-600/5", border: "border-emerald-500/20" },
          { label: "Avg Applicants/Job", value: data?.average_applicants_per_job || 0, icon: "📊", color: "from-purple-500/20 to-purple-600/5", border: "border-purple-500/20" },
          { label: "Offer Acceptance Rate", value: `${data?.offer_acceptance_rate || 0}%`, icon: "🤝", color: "from-amber-500/20 to-amber-600/5", border: "border-amber-500/20" },
        ].map((stat, idx) => (
          <div key={idx} className={`bg-gradient-to-br ${stat.color} bg-slate-900 p-6 rounded-3xl border ${stat.border} shadow-lg relative overflow-hidden group hover:scale-[1.02] transition-transform`}>
            <div className="flex justify-between items-start">
              <div>
                <p className="text-slate-400 text-sm font-medium mb-1">{stat.label}</p>
                <h3 className="text-3xl font-bold text-white">{stat.value}</h3>
              </div>
              <span className="text-2xl bg-slate-950 p-2 rounded-xl">{stat.icon}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
        {/* Funnel Chart (Visual Representation) */}
        <div className="bg-slate-900 rounded-3xl p-6 border border-slate-800 shadow-lg">
          <h2 className="text-xl font-bold text-white mb-6">🌪️ Pipeline Funnel</h2>
          <div className="space-y-3">
            {[
              { stage: 'applied', label: 'Applied', color: 'bg-blue-500' },
              { stage: 'screening', label: 'Screening', color: 'bg-amber-500' },
              { stage: 'shortlisted', label: 'Shortlisted', color: 'bg-cyan-500' },
              { stage: 'interview', label: 'Interview', color: 'bg-purple-500' },
              { stage: 'offer', label: 'Offer', color: 'bg-emerald-500' },
              { stage: 'hired', label: 'Hired', color: 'bg-green-500' },
            ].map((step, idx) => {
              const maxVal = data?.funnel?.applied || 1;
              const val = data?.funnel?.[step.stage] || 0;
              const percentage = Math.max(5, (val / maxVal) * 100);
              
              return (
                <div key={step.stage} className="flex items-center gap-4">
                  <div className="w-24 text-sm font-medium text-slate-400 text-right">{step.label}</div>
                  <div className="flex-1 flex items-center gap-3">
                    <div className="h-8 bg-slate-950 rounded-full w-full overflow-hidden relative">
                      <div 
                        className={`h-full ${step.color} rounded-full transition-all duration-1000 ease-out flex items-center justify-end px-3`}
                        style={{ width: `${percentage}%` }}
                      >
                      </div>
                    </div>
                    <span className="text-sm font-bold text-white w-10">{val}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Role Type Breakdown */}
        <div className="bg-slate-900 rounded-3xl p-6 border border-slate-800 shadow-lg flex flex-col">
          <h2 className="text-xl font-bold text-white mb-6">💼 Role Type Breakdown</h2>
          <div className="flex-1 grid grid-cols-1 sm:grid-cols-3 gap-4">
            {Object.entries(data?.role_type_breakdown || {}).map(([role, count]: any) => (
              <div key={role} className="bg-slate-950 p-6 rounded-2xl border border-slate-800 flex flex-col items-center justify-center text-center hover:border-teal-500/30 transition-colors">
                <span className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-teal-400 mb-2">
                  {count}
                </span>
                <span className="text-slate-400 text-sm font-medium uppercase tracking-wider">{role}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Top Jobs Table */}
      <div className="bg-slate-900 rounded-3xl p-6 border border-slate-800 shadow-lg overflow-hidden">
        <h2 className="text-xl font-bold text-white mb-6">🏆 Top Jobs by Applications</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-slate-800">
                <th className="pb-3 text-slate-400 font-medium text-sm">Job Title</th>
                <th className="pb-3 text-slate-400 font-medium text-sm">Status</th>
                <th className="pb-3 text-slate-400 font-medium text-sm text-right">Applicants</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {data?.top_jobs?.map((job: any) => (
                <tr key={job.id} className="hover:bg-slate-800/20 transition-colors">
                  <td className="py-4 text-white font-medium">{job.title}</td>
                  <td className="py-4">
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
                      {job.status}
                    </span>
                  </td>
                  <td className="py-4 text-right">
                    <span className="inline-block bg-gradient-to-r from-emerald-500/20 to-teal-500/20 text-emerald-400 px-3 py-1 rounded-lg font-bold">
                      {job.applicant_count}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
