"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function JobPipelinePage() {
  const params = useParams();
  const jobId = Number(params.id);
  const { user } = useAuth();
  
  const [job, setJob] = useState<any>(null);
  const [applicants, setApplicants] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [aiRankingLoading, setAiRankingLoading] = useState(false);
  const [selectedApplicant, setSelectedApplicant] = useState<any>(null);

  const stages = [
    "applied", "screening", "shortlisted", "interview", 
    "technical_test", "hr_round", "offer", "hired", "rejected"
  ];

  const stageColors: Record<string, string> = {
    applied: "bg-blue-500/10 text-blue-500 border-blue-500/20",
    screening: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    shortlisted: "bg-cyan-500/10 text-cyan-500 border-cyan-500/20",
    interview: "bg-purple-500/10 text-purple-500 border-purple-500/20",
    technical_test: "bg-indigo-500/10 text-indigo-500 border-indigo-500/20",
    hr_round: "bg-pink-500/10 text-pink-500 border-pink-500/20",
    offer: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    hired: "bg-green-500/10 text-green-500 border-green-500/20",
    rejected: "bg-rose-500/10 text-rose-500 border-rose-500/20"
  };

  const stageTitles: Record<string, string> = {
    applied: "📥 Applied",
    screening: "🔍 Screening",
    shortlisted: "⭐ Shortlisted",
    interview: "🗣️ Interview",
    technical_test: "💻 Technical Test",
    hr_round: "🤝 HR Round",
    offer: "📝 Offer",
    hired: "🎉 Hired",
    rejected: "❌ Rejected"
  };

  useEffect(() => {
    fetchData();
  }, [jobId]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [jobData, applicantsData] = await Promise.all([
        api.getJobPostDetail(jobId),
        api.getJobApplicants(jobId)
      ]);
      setJob(jobData);
      setApplicants(applicantsData);
    } catch (error) {
      console.error("Failed to fetch pipeline data", error);
    } finally {
      setLoading(false);
    }
  };

  const runAiRanking = async () => {
    try {
      setAiRankingLoading(true);
      await api.triggerAIRanking(jobId);
      await fetchData(); // Refresh data after ranking
    } catch (error) {
      console.error("AI Ranking failed", error);
    } finally {
      setAiRankingLoading(false);
    }
  };

  const updateStage = async (applicationId: number, newStage: string) => {
    try {
      await api.updateApplicationStage(applicationId, { stage: newStage });
      setApplicants(prev => prev.map(app => 
        app.id === applicationId ? { ...app, stage: newStage } : app
      ));
      setSelectedApplicant(null);
    } catch (error) {
      console.error("Failed to update stage", error);
    }
  };

  if (loading) {
    return (
      <div className="p-6 space-y-6">
        <div className="h-24 bg-slate-900 rounded-xl animate-pulse border border-slate-800"></div>
        <div className="flex gap-4 overflow-x-auto pb-4">
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="min-w-[300px] h-96 bg-slate-900 rounded-xl animate-pulse border border-slate-800"></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 h-full flex flex-col bg-slate-950 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4 bg-slate-900 p-6 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-emerald-500 to-teal-500"></div>
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">{job?.title || "Job Pipeline"}</h1>
          <div className="flex items-center gap-3 text-slate-400">
            <span>🏢 {job?.company_name || "Company"}</span>
            <span className="w-1 h-1 rounded-full bg-slate-600"></span>
            <span className="px-2 py-1 rounded-md text-xs font-medium bg-slate-800 border border-slate-700">
              {job?.status || "Active"}
            </span>
            <span className="w-1 h-1 rounded-full bg-slate-600"></span>
            <span>👥 {applicants.length} Applicants</span>
          </div>
        </div>
        <button 
          onClick={runAiRanking}
          disabled={aiRankingLoading}
          className="flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-50"
        >
          {aiRankingLoading ? "🤖 Analyzing Profiles..." : "🤖 Run AI Ranking"}
        </button>
      </div>

      {/* Pipeline Board */}
      <div className="flex-1 flex gap-6 overflow-x-auto pb-4 snap-x">
        {stages.map(stage => (
          <div key={stage} className="min-w-[320px] max-w-[320px] flex flex-col bg-slate-900/50 rounded-2xl border border-slate-800/80 snap-center">
            <div className="p-4 border-b border-slate-800 flex justify-between items-center bg-slate-900 rounded-t-2xl">
              <h3 className="font-semibold text-white">{stageTitles[stage]}</h3>
              <span className="px-2 py-1 bg-slate-800 rounded-lg text-xs font-medium text-slate-300">
                {applicants.filter(a => a.stage === stage).length}
              </span>
            </div>
            
            <div className="p-3 flex-1 overflow-y-auto space-y-3 custom-scrollbar">
              {applicants.filter(a => a.stage === stage).map(applicant => (
                <div 
                  key={applicant.id}
                  onClick={() => setSelectedApplicant(applicant)}
                  className="bg-slate-900 p-4 rounded-xl border border-slate-800 hover:border-emerald-500/50 hover:shadow-lg hover:shadow-emerald-500/10 transition-all cursor-pointer group relative overflow-hidden"
                >
                  <div className="absolute top-0 left-0 w-1 h-full bg-slate-800 group-hover:bg-emerald-500 transition-colors"></div>
                  <div className="flex justify-between items-start mb-3">
                    <h4 className="font-medium text-white truncate pr-2">{applicant.student_name}</h4>
                    {applicant.ai_match_score !== undefined && (
                      <span className={`text-xs font-bold px-2 py-1 rounded-md border ${
                        applicant.ai_match_score >= 80 ? "bg-emerald-500/10 text-emerald-500 border-emerald-500/20" :
                        applicant.ai_match_score >= 60 ? "bg-amber-500/10 text-amber-500 border-amber-500/20" :
                        "bg-rose-500/10 text-rose-500 border-rose-500/20"
                      }`}>
                        {applicant.ai_match_score}% Match
                      </span>
                    )}
                  </div>
                  <div className="text-sm text-slate-400 space-y-1">
                    <p>🎓 {applicant.branch}</p>
                    <p>📊 CGPA: {applicant.cgpa}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Applicant Detail Modal */}
      {selectedApplicant && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-2xl overflow-hidden shadow-2xl relative">
            <div className="absolute top-0 left-0 w-full h-2 bg-gradient-to-r from-emerald-500 to-teal-500"></div>
            
            <div className="p-6 md:p-8">
              <div className="flex justify-between items-start mb-6">
                <div>
                  <h2 className="text-2xl font-bold text-white mb-2">{selectedApplicant.student_name}</h2>
                  <div className="flex gap-3 text-slate-400 text-sm">
                    <span>🎓 {selectedApplicant.branch}</span>
                    <span>•</span>
                    <span>📊 CGPA: {selectedApplicant.cgpa}</span>
                  </div>
                </div>
                <button 
                  onClick={() => setSelectedApplicant(null)}
                  className="p-2 hover:bg-slate-800 rounded-full text-slate-400 transition-colors"
                >
                  ✕
                </button>
              </div>

              {selectedApplicant.cover_letter && (
                <div className="mb-6 p-4 bg-slate-950 rounded-xl border border-slate-800 text-sm text-slate-300">
                  <h4 className="font-semibold text-white mb-2">📄 Cover Letter</h4>
                  <p className="whitespace-pre-wrap">{selectedApplicant.cover_letter}</p>
                </div>
              )}

              <div className="mb-8">
                <h4 className="font-semibold text-white mb-3">🔄 Move to Stage</h4>
                <div className="flex flex-wrap gap-2">
                  {stages.map(stage => (
                    <button
                      key={stage}
                      onClick={() => updateStage(selectedApplicant.id, stage)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium border transition-all ${
                        selectedApplicant.stage === stage 
                          ? stageColors[stage] 
                          : "bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700"
                      }`}
                    >
                      {stageTitles[stage].split(" ")[1] || stageTitles[stage]}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
