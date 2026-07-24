"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function PendingStudentsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [processingId, setProcessingId] = useState<number | null>(null);

  useEffect(() => {
    fetchPendingStudents();
  }, []);

  const fetchPendingStudents = async () => {
    try {
      setLoading(true);
      const res = await api.getPendingStudentProfiles();
      setStudents(res || []);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load pending student profiles." });
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (studentId: number) => {
    setProcessingId(studentId);
    setMessage(null);
    try {
      await api.approveStudentProfile(studentId);
      setMessage({ type: "success", text: "Student candidate profile approved and account activated!" });
      await fetchPendingStudents();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Approval failed." });
    } finally {
      setProcessingId(null);
    }
  };

  const handleReject = async (studentId: number) => {
    const reason = prompt("Enter profile rejection reason / feedback for student:");
    if (reason === null) return;

    setProcessingId(studentId);
    setMessage(null);
    try {
      await api.rejectStudentProfile(studentId, reason);
      setMessage({ type: "success", text: "Student candidate profile rejected with feedback." });
      await fetchPendingStudents();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Rejection failed." });
    } finally {
      setProcessingId(null);
    }
  };

  const [selectedStudentForAI, setSelectedStudentForAI] = useState<any | null>(null);

  return (
    <div className="space-y-8 pb-12">
      {/* Toast */}
      {message && (
        <div className={`p-4 rounded-2xl border flex items-center justify-between text-sm ${
          message.type === "success" ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300" : "bg-red-950/40 border-red-500/40 text-red-300"
        }`}>
          <p className="font-medium">{message.text}</p>
          <button onClick={() => setMessage(null)} className="text-xs">✕</button>
        </div>
      )}

      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">👥 Pending Student Profile Verification Reviews</h1>
          <p className="text-xs text-slate-400 mt-1">Review newly registered student candidates, verify enrollment credentials, inspect Gemini AI career recommendations, and activate accounts.</p>
        </div>
        <span className="text-xs bg-amber-500/10 text-amber-300 border border-amber-500/30 px-3.5 py-1.5 rounded-full font-bold font-mono shrink-0">
          {students.length} Pending {students.length === 1 ? "Review" : "Reviews"}
        </span>
      </div>

      {/* Roster Table */}
      {loading ? (
        <div className="h-64 bg-slate-900/40 border border-slate-800 rounded-3xl animate-pulse" />
      ) : students.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">✅</span>
          <h3 className="text-lg font-bold text-white">All Profiles Reviewed</h3>
          <p className="text-xs text-slate-400">There are no pending student candidate profiles awaiting administration review.</p>
        </div>
      ) : (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-slate-950 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-800">
                <tr>
                  <th className="px-5 py-4">Student Candidate</th>
                  <th className="px-5 py-4">Enrollment Number</th>
                  <th className="px-5 py-4">Roll No</th>
                  <th className="px-5 py-4">Branch / Div</th>
                  <th className="px-5 py-4">Passing Year</th>
                  <th className="px-5 py-4">CGPA</th>
                  <th className="px-5 py-4">Status</th>
                  <th className="px-5 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {students.map((st: any) => (
                  <tr key={st.student_id} className="hover:bg-slate-800/30 transition-all">
                    <td className="px-5 py-4">
                      <div>
                        <p className="font-bold text-white text-sm">{st.full_name}</p>
                        <p className="text-slate-400 text-[11px]">{st.email}</p>
                      </div>
                    </td>
                    <td className="px-5 py-4 font-mono text-slate-300">{st.enrollment_number}</td>
                    <td className="px-5 py-4 font-mono text-purple-400 font-bold">{st.roll_number || "N/A"}</td>
                    <td className="px-5 py-4">
                      <span className="text-white font-bold">{st.branch || st.course || "N/A"}</span>
                      {st.division && st.division !== "N/A" && (
                        <span className="text-[10px] bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded ml-1 font-mono">Div {st.division}</span>
                      )}
                    </td>
                    <td className="px-5 py-4 font-mono text-amber-400 font-bold">{st.passing_year || "N/A"}</td>
                    <td className="px-5 py-4 font-bold text-emerald-400 font-mono">{st.current_cgpa ? st.current_cgpa.toFixed(2) : "0.00"}</td>
                    <td className="px-5 py-4 whitespace-nowrap">
                      <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/30 uppercase tracking-wider whitespace-nowrap inline-block shrink-0">
                        Pending Review
                      </span>
                    </td>
                    <td className="px-5 py-4 text-right">
                      <div className="flex items-center justify-end gap-2 flex-wrap">
                        <button
                          type="button"
                          onClick={() => setSelectedStudentForAI(st)}
                          className="px-3 py-1.5 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-bold transition-all cursor-pointer flex items-center gap-1"
                        >
                          🤖 AI Recommendations
                        </button>
                        <button
                          onClick={() => handleApprove(st.student_id)}
                          disabled={processingId === st.student_id}
                          className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all cursor-pointer shadow-md"
                        >
                          Approve ✅
                        </button>
                        <button
                          onClick={() => handleReject(st.student_id)}
                          disabled={processingId === st.student_id}
                          className="px-3 py-1.5 rounded-xl bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 text-xs font-bold transition-all cursor-pointer"
                        >
                          Reject ❌
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* AI Recommendations & Resume Inspection Modal */}
      {selectedStudentForAI && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <span>🤖 Gemini AI Career Analysis</span>
                </h3>
                <p className="text-xs text-slate-400">{selectedStudentForAI.full_name} ({selectedStudentForAI.enrollment_number})</p>
              </div>
              <button onClick={() => setSelectedStudentForAI(null)} className="text-slate-400 hover:text-white font-bold">✕</button>
            </div>

            <div className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3 bg-slate-950 p-4 rounded-2xl border border-slate-800">
                <div>
                  <span className="text-[10px] text-slate-500 block uppercase font-bold">Branch & Division</span>
                  <span className="text-white font-bold">{selectedStudentForAI.branch} (Div {selectedStudentForAI.division})</span>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 block uppercase font-bold">Passing Year</span>
                  <span className="text-amber-400 font-bold font-mono">{selectedStudentForAI.passing_year}</span>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 block uppercase font-bold">Academic CGPA</span>
                  <span className="text-emerald-400 font-bold font-mono">{selectedStudentForAI.current_cgpa}</span>
                </div>
                <div>
                  <span className="text-[10px] text-slate-500 block uppercase font-bold">ATS Resume Score</span>
                  <span className="text-purple-400 font-bold font-mono">{selectedStudentForAI.resume_score}/100</span>
                </div>
              </div>

              <div className="bg-slate-950 border border-purple-500/30 p-4 rounded-2xl space-y-2">
                <h4 className="font-bold text-purple-300 text-xs uppercase tracking-wider flex items-center gap-1.5">
                  <span>💡 Gemini AI Placement Guidance Recommendations</span>
                </h4>
                <ul className="space-y-1.5 text-slate-300">
                  {Array.isArray(selectedStudentForAI.ai_recommendations) ? (
                    selectedStudentForAI.ai_recommendations.map((rec: string, idx: number) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="text-emerald-400 font-bold">•</span>
                        <span>{rec}</span>
                      </li>
                    ))
                  ) : (
                    <li className="text-slate-400">Complete candidate profile & submit verified skills for deep AI analysis.</li>
                  )}
                </ul>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setSelectedStudentForAI(null)}
                className="px-4 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold hover:bg-slate-700 transition-all cursor-pointer"
              >
                Close Analysis
              </button>
              <button
                type="button"
                onClick={() => {
                  const sId = selectedStudentForAI.student_id;
                  setSelectedStudentForAI(null);
                  handleApprove(sId);
                }}
                className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
              >
                Approve & Activate Profile ✅
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
