"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function StudentPlacementsPage() {
  const [drives, setDrives] = useState<any[]>([]);
  const [myApplications, setMyApplications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [applyingDriveId, setApplyingDriveId] = useState<number | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [drivesRes, appsRes] = await Promise.all([
        api.getPlacementDrives(),
        api.getStudentApplications()
      ]);
      setDrives(drivesRes || []);
      setMyApplications(appsRes || []);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load placement drives." });
    } finally {
      setLoading(false);
    }
  };

  const handleApply = async (driveId: number) => {
    setApplyingDriveId(driveId);
    setMessage(null);
    try {
      await api.applyPlacementDrive(driveId);
      setMessage({ type: "success", text: "Application submitted successfully!" });
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Application failed." });
    } finally {
      setApplyingDriveId(null);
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
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">🚀 Placement Drives & Opportunities Board</h1>
          <p className="text-xs text-slate-400 mt-1">Explore active campus recruitment drives, verify live eligibility criteria, and submit applications.</p>
        </div>
      </div>

      {/* Active Applications Status Pipeline */}
      {myApplications.length > 0 && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4">
          <h3 className="text-md font-bold text-white border-b border-slate-800 pb-3 flex items-center gap-2">
            <span>📌 My Active Placement Applications</span>
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {myApplications.map((app: any) => (
              <div key={app.id} className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <h4 className="font-bold text-white text-sm">{app.company_name}</h4>
                  <p className="text-xs font-medium text-emerald-400 mt-0.5">{app.role_title} ({app.package_lpa} LPA)</p>
                  <p className="text-[11px] text-slate-500 mt-1">Applied: {app.applied_at}</p>
                </div>
                <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                  app.status === "selected" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30" :
                  app.status === "rejected" ? "bg-red-500/10 text-red-400 border border-red-500/30" :
                  "bg-blue-500/10 text-blue-400 border border-blue-500/30"
                }`}>
                  {app.status.replace("_", " ")}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Placement Drives List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          <div className="h-64 bg-slate-900/40 rounded-3xl" />
          <div className="h-64 bg-slate-900/40 rounded-3xl" />
        </div>
      ) : drives.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">💼</span>
          <h3 className="text-lg font-bold text-white">No Placement Drives Available</h3>
          <p className="text-xs text-slate-400">Check back soon for new campus recruitment drives published by your institute administration.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {drives.map((d: any) => (
            <div key={d.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 transition-all flex flex-col justify-between hover:border-slate-700">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                    {d.package_lpa} LPA
                  </span>
                  <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full ${
                    d.is_eligible ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30" : "bg-red-500/10 text-red-400 border border-red-500/30"
                  }`}>
                    {d.is_eligible ? "Eligible Candidate ✅" : "Criteria Not Met ❌"}
                  </span>
                </div>
                <div>
                  <h3 className="text-lg font-bold text-white">{d.company_name}</h3>
                  <p className="text-xs font-medium text-emerald-400 mt-0.5">{d.role_title}</p>
                </div>

                <div className="pt-2 border-t border-slate-800/80 grid grid-cols-2 gap-2 text-[11px]">
                  <div className="bg-slate-950 p-2.5 rounded-xl border border-slate-800">
                    <span className="text-slate-500 block">Min CGPA</span>
                    <span className="font-bold text-white">{d.min_cgpa}</span>
                  </div>
                  <div className="bg-slate-950 p-2.5 rounded-xl border border-slate-800">
                    <span className="text-slate-500 block">Min Score</span>
                    <span className="font-bold text-white">{d.min_verification_score}%</span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
                {d.has_applied ? (
                  <span className="px-4 py-2 rounded-xl bg-slate-800 text-emerald-400 text-xs font-bold w-full text-center">
                    Applied ({d.application_status})
                  </span>
                ) : (
                  <button
                    onClick={() => handleApply(d.id)}
                    disabled={!d.is_eligible || applyingDriveId === d.id}
                    className={`w-full py-2.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                      d.is_eligible 
                        ? "bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-lg shadow-emerald-950/40"
                        : "bg-slate-800 text-slate-500 cursor-not-allowed"
                    }`}
                  >
                    {applyingDriveId === d.id ? "Submitting..." : d.is_eligible ? "Submit Application 🚀" : "Ineligible for Drive"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
