"use client";

import { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function StudentJobBoardPage() {
  const [jobs, setJobs] = useState<any[]>([]);
  const [myApps, setMyApps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterRole, setFilterRole] = useState("All");
  const [searchLocation, setSearchLocation] = useState("");
  
  const [applyingJobId, setApplyingJobId] = useState<number | null>(null);
  const [coverLetter, setCoverLetter] = useState("");
  const [isApplying, setIsApplying] = useState(false);

  const stageColors: Record<string, string> = {
    applied: "text-blue-400 border-blue-400/30 bg-blue-400/10",
    screening: "text-amber-400 border-amber-400/30 bg-amber-400/10",
    shortlisted: "text-cyan-400 border-cyan-400/30 bg-cyan-400/10",
    interview: "text-purple-400 border-purple-400/30 bg-purple-400/10",
    offer: "text-emerald-400 border-emerald-400/30 bg-emerald-400/10",
    rejected: "text-rose-400 border-rose-400/30 bg-rose-400/10",
  };

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [jobsData, myAppsData] = await Promise.all([
        api.getPublicJobs(),
        api.getMyJobApplications()
      ]);
      setJobs(jobsData || []);
      setMyApps(myAppsData || []);
    } catch (error) {
      console.error("Failed to fetch jobs", error);
    } finally {
      setLoading(false);
    }
  };

  const handleApply = async () => {
    if (!applyingJobId) return;
    try {
      setIsApplying(true);
      await api.applyToJob(applyingJobId, { cover_letter: coverLetter });
      await fetchData();
      setApplyingJobId(null);
      setCoverLetter("");
    } catch (error) {
      console.error("Failed to apply", error);
    } finally {
      setIsApplying(false);
    }
  };

  const hasApplied = (jobId: number) => {
    return myApps.some(app => app.job_id === jobId);
  };

  const filteredJobs = jobs.filter(job => {
    if (filterRole !== "All" && job.role_type !== filterRole) return false;
    if (searchLocation && !job.location?.toLowerCase().includes(searchLocation.toLowerCase())) return false;
    return true;
  });

  if (loading) {
    return (
      <div className="p-6 space-y-8 bg-slate-950 min-h-screen">
        <div className="h-12 w-64 bg-slate-900 rounded-lg animate-pulse mb-8"></div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="h-64 bg-slate-900 rounded-3xl animate-pulse border border-slate-800"></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto min-h-screen bg-slate-950">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">🚀 Job Opportunities</h1>
          <p className="text-slate-400">Discover and apply to your dream roles.</p>
        </div>
        
        <div className="flex flex-wrap gap-4 w-full md:w-auto">
          <select 
            className="bg-slate-900 border border-slate-800 text-slate-300 rounded-xl px-4 py-2 focus:ring-2 focus:ring-emerald-500 outline-none"
            value={filterRole}
            onChange={(e) => setFilterRole(e.target.value)}
          >
            <option value="All">All Roles</option>
            <option value="Full-Time">Full-Time</option>
            <option value="Internship">Internship</option>
            <option value="Contract">Contract</option>
          </select>
          <input 
            type="text" 
            placeholder="📍 Search Location..." 
            className="bg-slate-900 border border-slate-800 text-slate-300 rounded-xl px-4 py-2 focus:ring-2 focus:ring-emerald-500 outline-none flex-1 md:flex-none"
            value={searchLocation}
            onChange={(e) => setSearchLocation(e.target.value)}
          />
        </div>
      </div>

      {myApps.length > 0 && (
        <div className="mb-12">
          <h2 className="text-xl font-bold text-white mb-6 border-b border-slate-800 pb-2 inline-block">📝 My Applications</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {myApps.map(app => {
              const stageKey = (app.stage || app.current_stage || "applied").toLowerCase();
              return (
              <div key={app.id || app.application_id} className="bg-slate-900 p-5 rounded-2xl border border-slate-800 flex flex-col">
                <div className="flex justify-between items-start mb-2">
                  <h3 className="font-bold text-white truncate pr-4">{app.job_title || "Job Application"}</h3>
                  <span className={`px-2 py-1 rounded-md text-xs font-bold border ${stageColors[stageKey] || stageColors.applied}`}>
                    {stageKey.toUpperCase().replace("_", " ")}
                  </span>
                </div>
                <p className="text-slate-400 text-sm mb-4">🏢 {app.company_name || "Company"}</p>
                <div className="mt-auto h-2 bg-slate-950 rounded-full overflow-hidden">
                  <div className={`h-full rounded-full transition-all ${
                    stageKey === "hired" || stageKey === "joined" || stageKey === "offer" ? "bg-emerald-500 w-full" :
                    stageKey === "rejected" ? "bg-rose-500 w-full" :
                    stageKey === "interview" ? "bg-purple-500 w-3/4" :
                    stageKey === "screening" || stageKey === "shortlisted" ? "bg-cyan-500 w-1/2" :
                    "bg-blue-500 w-1/4"
                  }`}></div>
                </div>
              </div>
              );
            })}
          </div>
        </div>
      )}

      <div>
        <h2 className="text-xl font-bold text-white mb-6 border-b border-slate-800 pb-2 inline-block">🔍 Available Positions</h2>
        
        {filteredJobs.length === 0 ? (
          <div className="text-center py-20 bg-slate-900/50 rounded-3xl border border-slate-800 border-dashed">
            <p className="text-slate-400 text-lg">No jobs found matching your criteria. 😢</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredJobs.map(job => (
              <div key={job.id} className="bg-slate-900 p-6 rounded-3xl border border-slate-800 hover:border-emerald-500/30 transition-all hover:-translate-y-1 shadow-lg hover:shadow-emerald-500/5 group flex flex-col h-full">
                <div className="flex justify-between items-start mb-4">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-slate-800 rounded-xl flex items-center justify-center text-2xl group-hover:scale-110 transition-transform">
                      🏢
                    </div>
                    <div>
                      <h3 className="font-bold text-lg text-white group-hover:text-emerald-400 transition-colors line-clamp-1">{job.title}</h3>
                      <p className="text-slate-400 text-sm">{job.company_name}</p>
                    </div>
                  </div>
                </div>
                
                <div className="flex flex-wrap gap-2 mb-4">
                  <span className="px-2 py-1 bg-slate-800 rounded-md text-xs font-medium text-slate-300">
                    📍 {job.location || "Remote"}
                  </span>
                  <span className="px-2 py-1 bg-slate-800 rounded-md text-xs font-medium text-slate-300">
                    💼 {job.role_type}
                  </span>
                  {job.salary_range && (
                    <span className="px-2 py-1 bg-slate-800 rounded-md text-xs font-medium text-slate-300">
                      💰 {job.salary_range}
                    </span>
                  )}
                </div>

                <div className="mt-auto pt-6 flex gap-3">
                  {hasApplied(job.id) ? (
                    <button disabled className="flex-1 bg-slate-800 text-emerald-400 font-bold py-2.5 rounded-xl border border-slate-700/50 flex items-center justify-center gap-2">
                      <span>✓</span> Applied
                    </button>
                  ) : (
                    <button 
                      onClick={() => setApplyingJobId(job.id)}
                      className="flex-1 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-medium py-2.5 rounded-xl transition-all shadow-lg shadow-emerald-500/20"
                    >
                      Apply Now
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Apply Modal */}
      {applyingJobId && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-lg overflow-hidden shadow-2xl relative">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-emerald-500 to-teal-500"></div>
            <div className="p-8">
              <h2 className="text-2xl font-bold text-white mb-2">Apply for Position</h2>
              <p className="text-slate-400 mb-6">You're applying for <strong className="text-emerald-400">{jobs.find(j => j.id === applyingJobId)?.title}</strong>.</p>
              
              <div className="mb-6">
                <label className="block text-sm font-medium text-slate-300 mb-2">Cover Letter (Optional)</label>
                <textarea 
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-4 text-slate-300 focus:ring-2 focus:ring-emerald-500 outline-none resize-none h-32"
                  placeholder="Why are you a great fit for this role?"
                  value={coverLetter}
                  onChange={(e) => setCoverLetter(e.target.value)}
                ></textarea>
              </div>

              <div className="flex gap-4">
                <button 
                  onClick={() => setApplyingJobId(null)}
                  className="flex-1 py-3 bg-slate-800 hover:bg-slate-700 text-white rounded-xl font-medium transition-colors"
                >
                  Cancel
                </button>
                <button 
                  onClick={handleApply}
                  disabled={isApplying}
                  className="flex-1 py-3 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-50"
                >
                  {isApplying ? "Submitting..." : "Submit Application"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
