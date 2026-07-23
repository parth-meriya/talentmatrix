"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl } from "@/services/api";

export default function StudentResumePage() {
  const [activeResume, setActiveResume] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [verification, setVerification] = useState<any>(null);
  const [verHistory, setVerHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [resActive, resHistory, verDetails, verHistoryData] = await Promise.all([
        api.getActiveResume(),
        api.getResumeHistory(),
        api.getVerificationDetails(),
        api.getVerificationHistoryTimeline()
      ]);
      setActiveResume(resActive);
      setHistory(resHistory || []);
      setVerification(verDetails);
      setVerHistory(verHistoryData || []);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load resume & verification data." });
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 10 * 1024 * 1024) {
      setMessage({ type: "error", text: "File size exceeds maximum 10MB limit." });
      return;
    }

    setUploading(true);
    setMessage(null);
    try {
      const res = await api.uploadResumeFile(file);
      setMessage({ type: "success", text: res.message || "Resume version uploaded successfully!" });
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Resume upload failed." });
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteVersion = async (versionId: number) => {
    if (!confirm("Are you sure you want to delete this resume version?")) return;
    setMessage(null);
    try {
      await api.deleteResumeVersion(versionId);
      setMessage({ type: "success", text: "Resume version deleted." });
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to delete resume version." });
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Toast Alert */}
      {message && (
        <div className={`p-4 rounded-2xl border flex items-center justify-between text-sm ${
          message.type === "success" ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300" : "bg-red-950/40 border-red-500/40 text-red-300"
        }`}>
          <p className="font-medium">{message.text}</p>
          <button onClick={() => setMessage(null)} className="text-xs font-bold">✕</button>
        </div>
      )}

      {/* Page Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">📄 Candidate Verification & Resume Hub</h1>
          <p className="text-xs text-slate-400 mt-1">Manage resume versions, track admin review feedback, and monitor your live Candidate Verification Score.</p>
        </div>
        <label className="px-6 py-3 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer flex items-center gap-2 self-start md:self-auto">
          <span>{uploading ? "Uploading..." : "📤 Upload New Version"}</span>
          <input type="file" accept=".pdf,.docx" onChange={handleFileUpload} disabled={uploading} className="hidden" />
        </label>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-pulse">
          <div className="h-64 bg-slate-900/40 rounded-3xl lg:col-span-2" />
          <div className="h-64 bg-slate-900/40 rounded-3xl" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Candidate Verification Score Card */}
          <div className="lg:col-span-1 bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-6 flex flex-col justify-between">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider">Candidate Verification</h3>
                <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                  {verification?.badge || "Placement Ready"}
                </span>
              </div>

              {/* Animated Progress Ring / Large Display */}
              <div className="bg-slate-950 p-6 rounded-2xl border border-slate-800 text-center space-y-2">
                <span className="text-4xl font-extrabold text-white tracking-tight">
                  {verification?.overall_score || 85.0}<span className="text-lg text-emerald-400">/100</span>
                </span>
                <p className="text-xs text-slate-400">Confidence Score: <strong className="text-white">{verification?.confidence_score}%</strong></p>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden mt-3">
                  <div 
                    className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full transition-all duration-1000" 
                    style={{ width: `${verification?.overall_score || 85}%` }} 
                  />
                </div>
              </div>

              {/* Score Breakdown Metrics */}
              <div className="space-y-3 pt-2">
                <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Score Breakdown</h4>

                <div className="space-y-2 text-xs">
                  <div className="flex justify-between text-slate-300">
                    <span>📄 Resume Quality (25%)</span>
                    <span className="font-bold text-white">{verification?.breakdown?.resume_quality?.score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-emerald-500 h-full" style={{ width: `${verification?.breakdown?.resume_quality?.score || 80}%` }} />
                  </div>

                  <div className="flex justify-between text-slate-300 pt-1">
                    <span>👤 Profile Completion (20%)</span>
                    <span className="font-bold text-white">{verification?.breakdown?.profile_completion?.score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-teal-500 h-full" style={{ width: `${verification?.breakdown?.profile_completion?.score || 90}%` }} />
                  </div>

                  <div className="flex justify-between text-slate-300 pt-1">
                    <span>💻 Projects (20%)</span>
                    <span className="font-bold text-white">{verification?.breakdown?.projects?.score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-blue-500 h-full" style={{ width: `${verification?.breakdown?.projects?.score || 75}%` }} />
                  </div>

                  <div className="flex justify-between text-slate-300 pt-1">
                    <span>⚙️ Verified Skills (15%)</span>
                    <span className="font-bold text-white">{verification?.breakdown?.skills?.score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-purple-500 h-full" style={{ width: `${verification?.breakdown?.skills?.score || 85}%` }} />
                  </div>

                  <div className="flex justify-between text-slate-300 pt-1">
                    <span>📝 Assessments (20%)</span>
                    <span className="font-bold text-white">{verification?.breakdown?.assessments?.score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                    <div className="bg-indigo-500 h-full" style={{ width: `${verification?.breakdown?.assessments?.score || 80}%` }} />
                  </div>
                </div>
              </div>
            </div>

            {/* Improvement Suggestions */}
            <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800/80 space-y-2">
              <h4 className="text-xs font-bold text-emerald-400 flex items-center gap-1.5">💡 Improvement Recommendations</h4>
              <ul className="text-[11px] text-slate-400 space-y-1 list-disc pl-4">
                {verification?.improvement_suggestions?.map((sug: string, i: number) => (
                  <li key={i}>{sug}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Active Resume & Version History Column */}
          <div className="lg:col-span-2 space-y-6">
            {/* Active Resume Card */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-lg font-bold text-white">Official Active Resume</h3>
                    {activeResume?.is_active && (
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                        Active Official
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">
                    {activeResume?.has_resume ? `Version #${activeResume.version_number} • ${activeResume.file_name}` : "No active resume"}
                  </p>
                </div>

                <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                  activeResume?.status === "approved" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30" :
                  activeResume?.status === "needs_revision" ? "bg-amber-500/10 text-amber-400 border border-amber-500/30" :
                  activeResume?.status === "rejected" ? "bg-red-500/10 text-red-400 border border-red-500/30" :
                  "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                }`}>
                  {activeResume?.status?.replace("_", " ") || "Pending Review"}
                </span>
              </div>

              {activeResume?.has_resume ? (
                <div className="space-y-4">
                  {/* Admin Rating & Comments */}
                  <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Institute Admin Review</span>
                      <span className="text-xs font-bold text-amber-400">
                        {"★".repeat(Math.round(activeResume.review_rating || 4))} Rating ({activeResume.review_rating || 4}/5)
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 italic">
                      "{activeResume.review_feedback || "Submitted and awaiting formal administration review."}"
                    </p>
                  </div>

                  <div className="flex items-center justify-between pt-2">
                    <a
                      href={getFileUrl(activeResume.file_url)}
                      target="_blank"
                      rel="noreferrer"
                      className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition-all"
                    >
                      📥 View & Download Resume PDF ↗
                    </a>
                    <span className="text-xs text-slate-500 font-mono">Uploaded: {activeResume.created_at}</span>
                  </div>
                </div>
              ) : (
                <div className="p-8 text-center space-y-3">
                  <span className="text-3xl">📄</span>
                  <p className="text-xs text-slate-400">Upload your PDF/DOCX resume to submit for institute administration review.</p>
                </div>
              )}
            </div>

            {/* Version History Table */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4">
              <h3 className="text-md font-bold text-white border-b border-slate-800 pb-3 flex items-center justify-between">
                <span>📚 Resume Version History & Archive</span>
                <span className="text-xs text-slate-400 font-normal">{history.length} Versions</span>
              </h3>

              {history.length === 0 ? (
                <p className="text-xs text-slate-400 text-center py-4">No version history records found.</p>
              ) : (
                <div className="divide-y divide-slate-800">
                  {history.map((ver: any) => (
                    <div key={ver.id} className="py-3 flex items-center justify-between text-xs">
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-white font-mono">Version #{ver.version_number}</span>
                          {ver.is_active && (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                              Active
                            </span>
                          )}
                          <span className="text-slate-400 font-medium truncate max-w-[200px]">{ver.file_name}</span>
                        </div>
                        <p className="text-[11px] text-slate-500">Uploaded: {ver.created_at}</p>
                      </div>

                      <div className="flex items-center gap-3">
                        <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                          ver.status === "approved" ? "bg-emerald-500/10 text-emerald-400" :
                          ver.status === "needs_revision" ? "bg-amber-500/10 text-amber-400" :
                          "bg-blue-500/10 text-blue-400"
                        }`}>
                          {ver.status?.replace("_", " ")}
                        </span>
                        <a href={getFileUrl(ver.file_url)} target="_blank" rel="noreferrer" className="text-slate-400 hover:text-white font-bold">
                          View ↗
                        </a>
                        <button
                          onClick={() => handleDeleteVersion(ver.id)}
                          className="text-red-400 hover:text-red-300 font-bold ml-1"
                        >
                          ✕
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
