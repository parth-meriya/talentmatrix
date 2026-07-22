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
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">👥 Pending Student Profile Verification Reviews</h1>
        <p className="text-xs text-slate-400 mt-1">Review newly registered student candidates, verify enrollment credentials, and activate accounts.</p>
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
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-800">
                <tr>
                  <th className="px-6 py-4">Student Candidate</th>
                  <th className="px-6 py-4">Enrollment Number</th>
                  <th className="px-6 py-4">Course</th>
                  <th className="px-6 py-4">CGPA</th>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {students.map((st: any) => (
                  <tr key={st.student_id} className="hover:bg-slate-800/30 transition-all">
                    <td className="px-6 py-4">
                      <div>
                        <p className="font-bold text-white text-sm">{st.full_name}</p>
                        <p className="text-slate-400 text-[11px]">{st.email}</p>
                      </div>
                    </td>
                    <td className="px-6 py-4 font-mono text-slate-300">{st.enrollment_number}</td>
                    <td className="px-6 py-4 text-slate-300">{st.course}</td>
                    <td className="px-6 py-4 font-bold text-emerald-400">{st.current_cgpa}</td>
                    <td className="px-6 py-4">
                      <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/30 uppercase tracking-wider">
                        Pending Review
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => handleApprove(st.student_id)}
                          disabled={processingId === st.student_id}
                          className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all cursor-pointer"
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
    </div>
  );
}
