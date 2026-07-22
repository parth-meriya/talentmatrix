"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function PendingResumesPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [processingId, setProcessingId] = useState<number | null>(null);

  useEffect(() => {
    fetchPendingResumes();
  }, []);

  const fetchPendingResumes = async () => {
    try {
      setLoading(true);
      const res = await api.getPendingResumes();
      setResumes(res || []);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load pending resumes." });
    } finally {
      setLoading(false);
    }
  };

  const handleReview = async (resumeId: number, status: "approved" | "rejected") => {
    let feedback = "";
    if (status === "rejected") {
      const input = prompt("Enter resume review feedback / formatting improvements for candidate:");
      if (input === null) return;
      feedback = input;
    }

    setProcessingId(resumeId);
    setMessage(null);
    try {
      await api.reviewResume(resumeId, status, feedback);
      setMessage({ type: "success", text: `Resume marked as ${status} successfully!` });
      await fetchPendingResumes();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Resume review action failed." });
    } finally {
      setProcessingId(null);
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
          <button onClick={() => setMessage(null)} className="text-xs">✕</button>
        </div>
      )}

      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">📄 Pending Resume Verification Reviews</h1>
        <p className="text-xs text-slate-400 mt-1">Review candidate resume uploads, verify ATS metrics, and approve official resumes for placement drives.</p>
      </div>

      {/* Resumes Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-pulse">
          <div className="h-48 bg-slate-900/40 border border-slate-800 rounded-3xl" />
          <div className="h-48 bg-slate-900/40 border border-slate-800 rounded-3xl" />
        </div>
      ) : resumes.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">📄</span>
          <h3 className="text-lg font-bold text-white">No Pending Resume Reviews</h3>
          <p className="text-xs text-slate-400">All student candidate resume uploads have been reviewed and processed.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {resumes.map((r: any) => (
            <div key={r.resume_id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 hover:border-slate-700 transition-all flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 font-mono">
                    Version #{r.version_number}
                  </span>
                  <span className="text-[11px] text-slate-500">{r.uploaded_at}</span>
                </div>
                <div>
                  <h3 className="text-md font-bold text-white">{r.student_name}</h3>
                  <p className="text-xs text-slate-400 font-mono">{r.enrollment_number}</p>
                </div>
                <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800/80 flex items-center justify-between">
                  <span className="text-xs text-emerald-400 font-medium truncate max-w-[200px]">📎 {r.file_name}</span>
                  <a href={r.file_url} target="_blank" rel="noreferrer" className="text-xs font-bold text-slate-300 hover:text-white hover:underline">
                    View Resume ↗
                  </a>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-end gap-3">
                <button
                  onClick={() => handleReview(r.resume_id, "approved")}
                  disabled={processingId === r.resume_id}
                  className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all cursor-pointer"
                >
                  Approve Official ✅
                </button>
                <button
                  onClick={() => handleReview(r.resume_id, "rejected")}
                  disabled={processingId === r.resume_id}
                  className="px-3.5 py-2 rounded-xl bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 text-xs font-bold transition-all cursor-pointer"
                >
                  Reject & Feedback ❌
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
