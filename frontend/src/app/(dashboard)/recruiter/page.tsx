"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function RecruiterDashboard() {
  const { token } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await api.getRecruiterDashboard();
        setData(response);
      } catch (error) {
        console.error("Failed to fetch dashboard data:", error);
      } finally {
        setLoading(false);
      }
    };

    if (token) {
      fetchData();
    }
  }, [token]);

  if (loading) {
    return (
      <div className="p-8 space-y-6 max-w-7xl mx-auto min-h-screen bg-slate-950">
        <div className="h-12 w-64 bg-slate-800 rounded-lg animate-pulse" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 bg-slate-800 rounded-xl animate-pulse" />
          ))}
        </div>
        <div className="h-64 bg-slate-800 rounded-xl animate-pulse" />
      </div>
    );
  }

  const stageColors: Record<string, string> = {
    applied: "bg-blue-500/10 text-blue-500 border-blue-500/20",
    screening: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    shortlisted: "bg-cyan-500/10 text-cyan-500 border-cyan-500/20",
    interview: "bg-purple-500/10 text-purple-500 border-purple-500/20",
    technical_test: "bg-indigo-500/10 text-indigo-500 border-indigo-500/20",
    hr_round: "bg-pink-500/10 text-pink-500 border-pink-500/20",
    offer: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    hired: "bg-green-500/10 text-green-500 border-green-500/20",
    rejected: "bg-rose-500/10 text-rose-500 border-rose-500/20",
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8 min-h-screen bg-slate-950 text-white">
      {/* Header */}
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-emerald-400 to-teal-500 bg-clip-text text-transparent">
          {data?.company_name || "Company"} Recruiter Portal
        </h1>
        <p className="text-slate-400">Welcome back. Here is what is happening with your hiring pipeline.</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard title="Total Job Posts" value={data?.total_job_posts || 0} icon="📝" />
        <StatCard title="Active Listings" value={data?.active_job_posts || 0} icon="✨" />
        <StatCard title="Total Applicants" value={data?.total_applicants || 0} icon="👥" />
        <StatCard title="Hired Count" value={data?.hired_count || 0} icon="🎉" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Pipeline Funnel */}
        <div className="lg:col-span-1 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl">
          <h2 className="text-xl font-semibold mb-6 flex items-center gap-2">
            <span>📊</span> Hiring Pipeline
          </h2>
          <div className="space-y-4">
            {Object.entries(data?.pipeline_summary || {}).map(([stage, count]) => (
              <div key={stage} className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="capitalize text-slate-300">{stage.replace('_', ' ')}</span>
                  <span className="font-medium">{String(count)}</span>
                </div>
                <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-emerald-500 to-teal-500 rounded-full transition-all duration-1000"
                    style={{ width: `${Math.min(100, ((Number(count) || 0) / (data?.total_applicants || 1)) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Applications */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl overflow-hidden">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-semibold flex items-center gap-2">
              <span>⚡</span> Recent Applications
            </h2>
            <button className="text-sm text-emerald-400 hover:text-emerald-300 transition-colors">
              View All
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 text-sm">
                  <th className="pb-4 font-medium px-4">Candidate</th>
                  <th className="pb-4 font-medium px-4">Job Title</th>
                  <th className="pb-4 font-medium px-4">Stage</th>
                  <th className="pb-4 font-medium px-4">Match</th>
                  <th className="pb-4 font-medium px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {data?.recent_applications?.map((app: any) => (
                  <tr key={app.id} className="hover:bg-slate-800/50 transition-colors group">
                    <td className="py-4 px-4">
                      <div className="font-medium text-slate-200 group-hover:text-emerald-400 transition-colors">{app.student_name}</div>
                      <div className="text-xs text-slate-500">{app.branch} • {app.enrollment_number}</div>
                    </td>
                    <td className="py-4 px-4 text-sm text-slate-300">{app.job_title}</td>
                    <td className="py-4 px-4">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-medium border ${stageColors[app.current_stage?.toLowerCase()] || stageColors.applied}`}>
                        {app.current_stage?.replace('_', ' ') || 'Applied'}
                      </span>
                    </td>
                    <td className="py-4 px-4">
                      <div className="flex items-center gap-2">
                        <div className="font-semibold text-emerald-400">
                          {app.ai_match_score || 0}%
                        </div>
                      </div>
                    </td>
                    <td className="py-4 px-4 text-sm text-slate-500">
                      {new Date(app.applied_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
                {!data?.recent_applications?.length && (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-slate-500">
                      No recent applications found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon }: { title: string; value: number | string; icon: string }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl hover:shadow-emerald-900/20 hover:border-emerald-500/30 transition-all duration-300 group">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-slate-400 text-sm font-medium mb-1">{title}</p>
          <h3 className="text-3xl font-bold text-white group-hover:text-emerald-400 transition-colors">{value}</h3>
        </div>
        <div className="h-10 w-10 rounded-xl bg-slate-800 flex items-center justify-center text-xl group-hover:scale-110 transition-transform">
          {icon}
        </div>
      </div>
    </div>
  );
}
