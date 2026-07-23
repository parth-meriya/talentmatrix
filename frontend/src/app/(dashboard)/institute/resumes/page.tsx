"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl } from "@/services/api";

export default function PendingResumesPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Modal Review State
  const [activeModalResume, setActiveModalResume] = useState<any | null>(null);
  const [rating, setRating] = useState<number>(4.0);
  const [feedback, setFeedback] = useState<string>("");
  const [checklist, setChecklist] = useState({
    formatting: true,
    projects: true,
    skills: true,
    experience: true,
    education: true,
    links: true,
    grammar: true,
    overall_quality: true
  });
  const [submitting, setSubmitting] = useState(false);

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

  const openReviewModal = (resume: any) => {
    setActiveModalResume(resume);
    setRating(4.0);
    setFeedback("");
    setChecklist({
      formatting: true,
      projects: true,
      skills: true,
      experience: true,
      education: true,
      links: true,
      grammar: true,
      overall_quality: true
    });
  };

  const handleDecision = async (statusDecision: "approved" | "needs_revision" | "rejected") => {
    if (!activeModalResume) return;

    setSubmitting(true);
    setMessage(null);
    try {
      await api.submitResumeReviewDetails({
        resume_id: activeModalResume.id,
        status: statusDecision,
        review_rating: rating,
        feedback_comments: feedback || (statusDecision === "approved" ? "Approved by administration" : "Revision requested"),
        checklist
      });
      setMessage({ type: "success", text: `Resume Version #${activeModalResume.version_number} processed (${statusDecision.replace("_", " ")})!` });
      setActiveModalResume(null);
      await fetchPendingResumes();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to submit review." });
    } finally {
      setSubmitting(false);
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
        <p className="text-xs text-slate-400 mt-1">Review student candidate resume uploads, evaluate key checklist metrics, and approve official active resumes.</p>
      </div>

      {/* Resumes List */}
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
            <div key={r.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 hover:border-slate-700 transition-all flex flex-col justify-between">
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
                  <a href={getFileUrl(r.file_url)} target="_blank" rel="noreferrer" className="text-xs font-bold text-slate-300 hover:text-white hover:underline">
                    View Resume ↗
                  </a>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-end">
                <button
                  onClick={() => openReviewModal(r)}
                  className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition-all cursor-pointer"
                >
                  Inspect & Submit Review 🔍
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Review Modal */}
      {activeModalResume && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-bold text-white">Review Candidate Resume</h3>
                <p className="text-xs text-slate-400">{activeModalResume.student_name} ({activeModalResume.enrollment_number}) • Version #{activeModalResume.version_number}</p>
              </div>
              <button onClick={() => setActiveModalResume(null)} className="text-slate-400 hover:text-white font-bold">✕</button>
            </div>

            {/* Rating Selector */}
            <div className="space-y-2">
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider">Quality Rating (1 to 5 Stars)</label>
              <div className="flex items-center gap-2">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setRating(star)}
                    className={`text-xl transition-all ${star <= rating ? "text-amber-400 scale-110" : "text-slate-700"}`}
                  >
                    ★
                  </button>
                ))}
                <span className="text-xs font-bold text-white ml-2">{rating}.0 / 5.0</span>
              </div>
            </div>

            {/* 8-Point Review Checklist */}
            <div className="space-y-2">
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider">Evaluation Checklist</label>
              <div className="grid grid-cols-2 gap-2 text-xs bg-slate-950 p-4 rounded-2xl border border-slate-800">
                {Object.keys(checklist).map((key) => (
                  <label key={key} className="flex items-center gap-2 text-slate-300 capitalize cursor-pointer">
                    <input
                      type="checkbox"
                      checked={(checklist as any)[key]}
                      onChange={(e) => setChecklist({ ...checklist, [key]: e.target.checked })}
                      className="accent-emerald-500 rounded"
                    />
                    <span>{key.replace("_", " ")}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Detailed Feedback Comments */}
            <div className="space-y-2">
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider">Review Comments & Improvement Notes</label>
              <textarea
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                placeholder="Provide constructive review comments for the student..."
                rows={3}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            {/* Action Buttons */}
            <div className="flex items-center justify-end gap-2 pt-4 border-t border-slate-800">
              <button
                disabled={submitting}
                onClick={() => handleDecision("rejected")}
                className="px-4 py-2.5 rounded-xl bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 text-xs font-bold transition-all"
              >
                Reject ❌
              </button>
              <button
                disabled={submitting}
                onClick={() => handleDecision("needs_revision")}
                className="px-4 py-2.5 rounded-xl bg-amber-950/40 hover:bg-amber-900/60 border border-amber-500/40 text-amber-300 text-xs font-bold transition-all"
              >
                Request Revision ⚠️
              </button>
              <button
                disabled={submitting}
                onClick={() => handleDecision("approved")}
                className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition-all shadow-lg shadow-emerald-950/40"
              >
                {submitting ? "Processing..." : "Approve Official ✅"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
