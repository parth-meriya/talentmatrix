"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl, downloadFile } from "@/services/api";

export default function PendingResumesPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Filters & Search State
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedDept, setSelectedDept] = useState("all");
  const [selectedStatusTab, setSelectedStatusTab] = useState<"pending" | "approved" | "needs_revision" | "all">("pending");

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
    fetchAllResumes();
  }, []);

  const fetchAllResumes = async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      const res = await api.getAllInstituteResumes();
      setResumes(res || []);
    } catch (err: any) {
      console.warn("Fallback to pending resumes API:", err);
      try {
        const fallbackRes = await api.getPendingResumes();
        setResumes(fallbackRes || []);
      } catch (e: any) {
        setMessage({ type: "error", text: e.message || "Failed to load student resumes." });
      }
    } finally {
      if (showLoading) setLoading(false);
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
    if (!activeModalResume || submitting) return;

    setSubmitting(true);
    setMessage(null);

    // Optimistic UI update for instant feedback (zero buffering)
    const targetResumeId = activeModalResume.id;
    setResumes((prev) =>
      prev.map((r) =>
        r.id === targetResumeId
          ? { ...r, status: statusDecision, is_active: statusDecision === "approved" }
          : r
      )
    );

    try {
      await api.submitResumeReviewDetails({
        resume_id: targetResumeId,
        status: statusDecision,
        review_rating: rating,
        feedback_comments: feedback || (statusDecision === "approved" ? "Approved by administration" : "Revision requested"),
        checklist
      });
      setMessage({ type: "success", text: `Resume Version #${activeModalResume.version_number} processed (${statusDecision.replace("_", " ")})!` });
      setActiveModalResume(null);
      await fetchAllResumes(false);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to submit review." });
      await fetchAllResumes(false);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteResume = async (resumeId: number, studentName: string, versionNumber: number) => {
    if (!confirm(`Are you sure you want to delete Resume Version #${versionNumber} for ${studentName}? This action cannot be undone.`)) {
      return;
    }
    setMessage(null);
    // Optimistic UI Removal
    setResumes((prev) => prev.filter((r) => r.id !== resumeId));
    try {
      await api.deleteResumeVersion(resumeId);
      setMessage({ type: "success", text: `Resume Version #${versionNumber} for ${studentName} deleted successfully.` });
      await fetchAllResumes(false);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to delete resume version." });
      await fetchAllResumes(false);
    }
  };

  // Derive counts
  const pendingCount = resumes.filter((r) => r.status === "pending").length;
  const approvedCount = resumes.filter((r) => r.status === "approved" || r.is_active).length;
  const revisionCount = resumes.filter((r) => r.status === "needs_revision" || r.status === "rejected").length;

  // Filtered List
  const filteredResumes = resumes.filter((r) => {
    // Status Filter
    if (selectedStatusTab === "pending" && r.status !== "pending") return false;
    if (selectedStatusTab === "approved" && r.status !== "approved" && !r.is_active) return false;
    if (selectedStatusTab === "needs_revision" && r.status !== "needs_revision" && r.status !== "rejected") return false;

    // Department Filter
    if (selectedDept !== "all") {
      const dept = (r.department || "").toLowerCase();
      if (!dept.includes(selectedDept.toLowerCase())) return false;
    }

    // Search Query
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const name = (r.student_name || "").toLowerCase();
      const enroll = (r.enrollment_number || "").toLowerCase();
      const filename = (r.file_name || "").toLowerCase();
      return name.includes(q) || enroll.includes(q) || filename.includes(q);
    }

    return true;
  });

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

      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">📄 Institute Resume Hub & Section Manager</h1>
          <p className="text-xs text-slate-400 mt-1">Review student candidate resumes organized by department sections, inspect ATS metrics, and download documents cleanly.</p>
        </div>
        <button
          onClick={() => fetchAllResumes()}
          className="px-4 py-2.5 rounded-2xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold transition-all border border-slate-700 flex items-center gap-2 self-start md:self-auto cursor-pointer"
        >
          <span>🔄 Refresh List</span>
        </button>
      </div>

      {/* Status Tabs Navigation */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setSelectedStatusTab("pending")}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
            selectedStatusTab === "pending"
              ? "bg-amber-500/20 text-amber-300 border border-amber-500/40 shadow-lg shadow-amber-950/40"
              : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
          }`}
        >
          <span>⏳ Pending Review</span>
          <span className="px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 text-[10px] font-extrabold">{pendingCount}</span>
        </button>

        <button
          onClick={() => setSelectedStatusTab("approved")}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
            selectedStatusTab === "approved"
              ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 shadow-lg shadow-emerald-950/40"
              : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
          }`}
        >
          <span>✅ Approved & Active</span>
          <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[10px] font-extrabold">{approvedCount}</span>
        </button>

        <button
          onClick={() => setSelectedStatusTab("needs_revision")}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
            selectedStatusTab === "needs_revision"
              ? "bg-red-500/20 text-red-300 border border-red-500/40 shadow-lg shadow-red-950/40"
              : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
          }`}
        >
          <span>⚠️ Revision Requested</span>
          <span className="px-2 py-0.5 rounded-full bg-red-500/20 text-red-300 text-[10px] font-extrabold">{revisionCount}</span>
        </button>

        <button
          onClick={() => setSelectedStatusTab("all")}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
            selectedStatusTab === "all"
              ? "bg-purple-500/20 text-purple-300 border border-purple-500/40 shadow-lg shadow-purple-950/40"
              : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
          }`}
        >
          <span>📑 All Student Resumes</span>
          <span className="px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 text-[10px] font-extrabold">{resumes.length}</span>
        </button>
      </div>

      {/* Search & Department Section Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-slate-900/40 p-4 rounded-2xl border border-slate-800">
        <div className="md:col-span-2 relative">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="🔍 Search candidate name, enrollment number, or filename..."
            className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
          />
          {searchQuery && (
            <button onClick={() => setSearchQuery("")} className="absolute right-3 top-2.5 text-xs text-slate-500 hover:text-white">✕</button>
          )}
        </div>

        <div>
          <select
            value={selectedDept}
            onChange={(e) => setSelectedDept(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500 cursor-pointer"
          >
            <option value="all">🏢 All Departments / Sections</option>
            <option value="computer science">💻 Computer Science (CSE)</option>
            <option value="information technology">🌐 Information Technology (IT)</option>
            <option value="electronics">⚡ Electronics & Comm (ECE)</option>
            <option value="mechanical">⚙️ Mechanical Engineering</option>
            <option value="civil">🏗️ Civil Engineering</option>
          </select>
        </div>
      </div>

      {/* Resumes Roster */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          <div className="h-56 bg-slate-900/40 border border-slate-800 rounded-3xl" />
          <div className="h-56 bg-slate-900/40 border border-slate-800 rounded-3xl" />
          <div className="h-56 bg-slate-900/40 border border-slate-800 rounded-3xl" />
        </div>
      ) : filteredResumes.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">📄</span>
          <h3 className="text-lg font-bold text-white">No Student Resumes Found</h3>
          <p className="text-xs text-slate-400">
            {searchQuery || selectedDept !== "all"
              ? "No student candidate resumes matched your search or department filter."
              : "No student resumes found in this section."}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredResumes.map((r: any) => (
            <div
              key={r.id}
              className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 hover:border-slate-700 transition-all flex flex-col justify-between group"
            >
              <div className="space-y-3">
                {/* Badges Bar */}
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 font-mono">
                    Version #{r.version_number}
                  </span>
                  <span
                    className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full border whitespace-nowrap shrink-0 inline-block ${
                      r.status === "approved" || r.is_active
                        ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                        : r.status === "pending"
                        ? "bg-amber-500/10 text-amber-300 border-amber-500/30"
                        : "bg-red-500/10 text-red-300 border-red-500/30"
                    }`}
                  >
                    {r.status === "approved" || r.is_active ? "Approved ✅" : r.status === "pending" ? "Pending Review ⏳" : "Revision Needed ⚠️"}
                  </span>
                </div>

                {/* Candidate Info */}
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-purple-500 to-indigo-600 flex items-center justify-center text-white font-extrabold text-sm shadow-md shrink-0">
                    {(r.student_name || "S").charAt(0)}
                  </div>
                  <div className="overflow-hidden">
                    <h3 className="text-sm font-bold text-white group-hover:text-emerald-400 transition-colors truncate">{r.student_name}</h3>
                    <p className="text-[11px] text-slate-400 font-mono">{r.enrollment_number || "EN-CANDIDATE"}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-[10px] px-2 py-0.5 rounded-md bg-slate-950 border border-slate-800 text-slate-300 font-medium">
                        🏢 {r.department || "Computer Science"}
                      </span>
                      {r.cgpa && (
                        <span className="text-[10px] px-2 py-0.5 rounded-md bg-slate-950 border border-slate-800 text-emerald-400 font-bold">
                          CGPA {r.cgpa}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* File Details & Download Box */}
                <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-400 font-medium truncate max-w-[170px]">📎 {r.file_name}</span>
                    <span className="text-[10px] text-slate-500">{r.uploaded_at}</span>
                  </div>

                  <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between gap-2">
                    {/* Primary Instant Download Button */}
                    <button
                      type="button"
                      onClick={() => downloadFile(r.file_url, r.file_name || `${r.student_name}_Resume.pdf`)}
                      className="w-full py-2 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-semibold transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                    >
                      <span>📥 Download Resume</span>
                    </button>

                    {/* View Preview Button */}
                    <a
                      href={getFileUrl(r.file_url)}
                      target="_blank"
                      rel="noreferrer"
                      className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold border border-slate-700 transition-all shrink-0"
                    >
                      👁️ View
                    </a>
                  </div>
                </div>
              </div>

              {/* Inspect & Review Action Footer */}
              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
                <span className="text-[11px] text-slate-400 font-medium">
                  ATS Score: <strong className="text-emerald-400">{r.parsed_score || 85}/100</strong>
                </span>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDeleteResume(r.id, r.student_name || "Candidate", r.version_number)}
                    className="px-3 py-2 rounded-xl bg-red-950/40 hover:bg-red-900/60 text-red-300 border border-red-500/30 text-xs font-bold transition-all cursor-pointer"
                  >
                    🗑️ Delete
                  </button>
                  <button
                    type="button"
                    onClick={() => openReviewModal(r)}
                    className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-950/40 cursor-pointer"
                  >
                    Inspect & Review 🔍
                  </button>
                </div>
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

            {/* Quick Download Header */}
            <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
              <span className="text-xs text-slate-300 font-medium truncate max-w-[240px]">📎 {activeModalResume.file_name}</span>
              <button
                type="button"
                onClick={() => downloadFile(activeModalResume.file_url, activeModalResume.file_name || `${activeModalResume.student_name}_Resume.pdf`)}
                className="px-3 py-1.5 rounded-xl bg-purple-500/20 text-purple-300 border border-purple-500/40 text-xs font-bold hover:bg-purple-500/30 transition-all cursor-pointer flex items-center gap-1"
              >
                <span>📥 Download File</span>
              </button>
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
                    className={`text-xl transition-all cursor-pointer ${star <= rating ? "text-amber-400 scale-110" : "text-slate-700"}`}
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
                className="px-4 py-2.5 rounded-xl bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 text-xs font-bold transition-all cursor-pointer"
              >
                Reject ❌
              </button>
              <button
                disabled={submitting}
                onClick={() => handleDecision("needs_revision")}
                className="px-4 py-2.5 rounded-xl bg-amber-950/40 hover:bg-amber-900/60 border border-amber-500/40 text-amber-300 text-xs font-bold transition-all cursor-pointer"
              >
                Request Revision ⚠️
              </button>
              <button
                disabled={submitting}
                onClick={() => handleDecision("approved")}
                className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition-all shadow-lg shadow-emerald-950/40 cursor-pointer"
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
