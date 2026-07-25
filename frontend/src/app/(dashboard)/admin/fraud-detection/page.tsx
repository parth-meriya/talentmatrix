"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function AIFraudDetectionPage() {
  const { token } = useAuth();
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const res = await api.getFraudRiskLogs();
      setLogs(res || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchLogs();
  }, [token]);

  const handleResolve = async (id: number) => {
    try {
      await api.resolveFraudFlag(id, "Verified by Super Admin Audit");
      await fetchLogs();
    } catch (e: any) {
      alert(e.message || "Failed to resolve flag.");
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex items-center justify-between">
        <div>
          <span className="text-[10px] uppercase font-bold text-rose-400 tracking-widest bg-rose-500/10 px-3 py-1 rounded-full border border-rose-500/20">
            MODULE 29 • AI FRAUD DETECTION
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            🛡️ AI Fraud & Security Risk Console
          </h1>
          <p className="text-xs text-slate-400 mt-1">Automated scanning of duplicate resumes, fake certificates, copied Github projects, skill mismatches & cheating signals.</p>
        </div>
      </div>

      {/* Fraud Logs Table */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 overflow-x-auto shadow-2xl space-y-4">
        <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Flagged Candidate Fraud Risk Logs</h3>
        
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider">
              <th className="py-3 px-4">Candidate Student</th>
              <th className="py-3 px-4">Risk Level</th>
              <th className="py-3 px-4">Risk Score</th>
              <th className="py-3 px-4">Flagged Reasons</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 text-slate-300">
            {logs.map((log) => (
              <tr key={log.id}>
                <td className="py-3.5 px-4 font-bold text-white">
                  {log.student_name}
                  <span className="text-[10px] block text-slate-400 font-mono">{log.enrollment_number}</span>
                </td>

                <td className="py-3.5 px-4">
                  <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase border ${
                    log.risk_level === "Critical" ? "bg-red-500/20 border-red-500 text-red-400" :
                    log.risk_level === "High" ? "bg-rose-500/20 border-rose-500 text-rose-400" :
                    log.risk_level === "Medium" ? "bg-amber-500/20 border-amber-500 text-amber-400" :
                    "bg-emerald-500/20 border-emerald-500 text-emerald-400"
                  }`}>
                    {log.risk_level} Risk
                  </span>
                </td>

                <td className="py-3.5 px-4 font-black font-mono text-white">{log.risk_score} / 100</td>

                <td className="py-3.5 px-4 max-w-xs">
                  <ul className="list-disc list-inside space-y-0.5 text-[11px] text-slate-300">
                    {log.flagged_reasons?.map((reason: string, idx: number) => (
                      <li key={idx}>{reason}</li>
                    ))}
                  </ul>
                </td>

                <td className="py-3.5 px-4">
                  <span className={`text-[10px] font-bold uppercase ${log.is_resolved ? "text-emerald-400" : "text-amber-400"}`}>
                    {log.is_resolved ? "Resolved ✅" : "Pending Audit ⚠️"}
                  </span>
                </td>

                <td className="py-3.5 px-4">
                  {!log.is_resolved && (
                    <button
                      onClick={() => handleResolve(log.id)}
                      className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white text-[10px] font-bold rounded-lg transition-all cursor-pointer"
                    >
                      Resolve Flag
                    </button>
                  )}
                </td>
              </tr>
            ))}

            {logs.length === 0 && !loading && (
              <tr>
                <td colSpan={6} className="text-center py-8 text-slate-500">
                  Clean security standing. No fraud risk flags detected across candidate accounts.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
