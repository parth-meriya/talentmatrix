"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl, downloadFile } from "@/services/api";

export default function StudentPlacementsPage() {
  const [drives, setDrives] = useState<any[]>([]);
  const [myApplications, setMyApplications] = useState<any[]>([]);
  const [activeResume, setActiveResume] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [applyingDriveId, setApplyingDriveId] = useState<number | null>(null);
  const [applyingDrive, setApplyingDrive] = useState<any>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [drivesRes, appsRes, resumeRes] = await Promise.all([
        api.getPlacementDrives(),
        api.getStudentApplications(),
        api.getActiveResume().catch(() => null)
      ]);
      setDrives(drivesRes || []);
      setMyApplications(appsRes || []);
      setActiveResume(resumeRes);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load placement drives." });
    } finally {
      setLoading(false);
    }
  };

  const handleOpenApplyModal = (drive: any) => {
    setApplyingDrive(drive);
  };

  const handleConfirmApply = async () => {
    if (!applyingDrive) return;
    setApplyingDriveId(applyingDrive.id);
    setMessage(null);
    try {
      await api.applyPlacementDrive(applyingDrive.id, {
        resume_id: activeResume ? activeResume.id : undefined
      });
      setMessage({ type: "success", text: `Application submitted successfully for ${applyingDrive.company_name}!` });
      setApplyingDrive(null);
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Application failed." });
    } finally {
      setApplyingDriveId(null);
    }
  };

  const renderStatusPipeline = (status: string) => {
    const steps = [
      { key: "applied", label: "Applied" },
      { key: "shortlisted", label: "Shortlisted" },
      { key: "interview_scheduled", label: "Interview Scheduled" },
      { key: "selected", label: "Offered" }
    ];

    if (status === "rejected") {
      return (
        <span className="px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-red-500/10 text-red-400 border border-red-500/30">
          Application Not Selected ❌
        </span>
      );
    }

    const currentIdx = steps.findIndex((s) => s.key === status);
    const activeIndex = currentIdx >= 0 ? currentIdx : 0;

    return (
      <div className="flex items-center gap-1.5 text-[10px] font-bold">
        {steps.map((step, idx) => (
          <React.Fragment key={step.key}>
            <span className={`px-2.5 py-1 rounded-full border transition-all ${
              idx <= activeIndex
                ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/40"
                : "bg-slate-950 text-slate-500 border-slate-800"
            }`}>
              {step.label}
            </span>
            {idx < steps.length - 1 && (
              <span className={`text-xs ${idx < activeIndex ? "text-emerald-400" : "text-slate-700"}`}>➔</span>
            )}
          </React.Fragment>
        ))}
      </div>
    );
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

      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">💼 Placement Center</h1>
          <p className="text-xs text-slate-400 mt-1">Explore campus recruitment drives, verify eligibility criteria, attach approved resumes, and track live application status.</p>
        </div>
        {activeResume && (
          <div className="bg-slate-950 border border-slate-800 px-4 py-2.5 rounded-2xl flex items-center gap-3">
            <span className="text-xl">📄</span>
            <div>
              <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Attached Active Resume</span>
              <span className="text-xs text-emerald-400 font-bold">{activeResume.file_name} (v{activeResume.version_number})</span>
            </div>
          </div>
        )}
      </div>

      {/* Active Applications Status Pipeline */}
      {myApplications.length > 0 && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 shadow-xl">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-3 flex items-center gap-2">
            <span>📌 My Placement Applications & Interview Pipeline ({myApplications.length})</span>
          </h3>

          <div className="space-y-3">
            {myApplications.map((app: any) => (
              <div key={app.id} className="p-5 rounded-2xl bg-slate-950 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <h4 className="font-bold text-white text-sm">{app.company_name}</h4>
                  <p className="text-xs font-medium text-emerald-400 mt-0.5">{app.role_title} ({app.package_lpa} LPA)</p>
                  {app.interview_date && (
                    <p className="text-xs text-purple-300 font-semibold mt-1 bg-purple-500/10 px-2.5 py-1 rounded-lg border border-purple-500/20 inline-block">
                      📅 Scheduled Interview: {app.interview_date}
                    </p>
                  )}
                  {app.notes && (
                    <p className="text-xs text-slate-400 mt-1 italic">Note: "{app.notes}"</p>
                  )}
                </div>

                <div className="flex flex-col items-start md:items-end gap-2">
                  {renderStatusPipeline(app.status)}
                  <span className="text-[10px] text-slate-500 font-mono">Applied: {app.applied_at}</span>
                </div>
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
          <h3 className="text-lg font-bold text-white">No Active Recruitment Drives</h3>
          <p className="text-xs text-slate-400">Check back soon for new campus recruitment drives published by your institute administration.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {drives.map((d: any) => (
            <div key={d.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 transition-all flex flex-col justify-between hover:border-slate-700 shadow-xl">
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

                {d.jd_url && (
                  <button
                    type="button"
                    onClick={() => downloadFile(d.jd_url, d.jd_file_name || `${d.company_name}_JD.pdf`)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-semibold transition-all cursor-pointer"
                  >
                    <span>📄 Download JD (PDF)</span>
                  </button>
                )}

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

              <div className="pt-3 border-t border-slate-800">
                {d.has_applied ? (
                  <span className="px-4 py-2.5 rounded-xl bg-slate-800 text-emerald-400 text-xs font-bold block text-center uppercase tracking-wider">
                    Applied ({d.application_status})
                  </span>
                ) : (
                  <button
                    onClick={() => handleOpenApplyModal(d)}
                    disabled={!d.is_eligible}
                    className={`w-full py-2.5 rounded-2xl text-xs font-bold transition-all cursor-pointer ${
                      d.is_eligible 
                        ? "bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-lg shadow-emerald-950/40"
                        : "bg-slate-800 text-slate-500 cursor-not-allowed"
                    }`}
                  >
                    {d.is_eligible ? "Apply with Resume 🚀" : "Ineligible for Drive"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Apply Modal */}
      {applyingDrive && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-md w-full p-6 space-y-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white">🚀 Submit Application: {applyingDrive.company_name}</h3>
              <button onClick={() => setApplyingDrive(null)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-1">
                <span className="text-slate-400 block font-semibold">Position Role:</span>
                <span className="text-white font-bold text-sm block">{applyingDrive.role_title} ({applyingDrive.package_lpa} LPA)</span>
              </div>

              <div className="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-1">
                <span className="text-slate-400 block font-semibold">Attached Student Resume:</span>
                {activeResume ? (
                  <span className="text-emerald-400 font-bold block">{activeResume.file_name} (Version {activeResume.version_number})</span>
                ) : (
                  <span className="text-yellow-400 font-medium block">Default Student Profile Data</span>
                )}
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t border-slate-800">
              <button
                onClick={() => setApplyingDrive(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmApply}
                disabled={applyingDriveId === applyingDrive.id}
                className="px-6 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white text-xs font-bold cursor-pointer"
              >
                {applyingDriveId === applyingDrive.id ? "Submitting..." : "Confirm Application 🚀"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
