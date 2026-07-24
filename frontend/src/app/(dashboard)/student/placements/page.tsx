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
  const [actionLoadingId, setActionLoadingId] = useState<number | null>(null);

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

  const handleAcceptOffer = async (appId: number, companyName: string) => {
    if (!confirm(`Are you sure you want to ACCEPT the placement offer from ${companyName}?`)) return;
    setActionLoadingId(appId);
    setMessage(null);
    try {
      const res = await api.acceptOffer(appId);
      setMessage({ type: "success", text: res.message || `Accepted offer from ${companyName}!` });
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to accept offer." });
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleDeclineOffer = async (appId: number, companyName: string) => {
    if (!confirm(`Are you sure you want to DECLINE the placement offer from ${companyName}?`)) return;
    setActionLoadingId(appId);
    setMessage(null);
    try {
      const res = await api.declineOffer(appId);
      setMessage({ type: "success", text: res.message || `Declined offer from ${companyName}.` });
      await fetchData();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to decline offer." });
    } finally {
      setActionLoadingId(null);
    }
  };

  const renderStatusPipeline = (app: any) => {
    const status = app.status;
    const steps = [
      { key: "applied", label: "Applied" },
      { key: "shortlisted", label: "Shortlisted" },
      { key: "interview_scheduled", label: "Interview Scheduled" },
      { key: "offer_released", label: "Offer Released" },
      { key: "offer_accepted", label: "Accepted" }
    ];

    if (status === "rejected") {
      return (
        <span className="px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-red-500/10 text-red-400 border border-red-500/30 whitespace-nowrap inline-block shrink-0">
          Application Not Selected ❌
        </span>
      );
    }

    if (status === "offer_declined") {
      return (
        <span className="px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-500/10 text-amber-400 border border-amber-500/30 whitespace-nowrap inline-block shrink-0">
          Offer Declined ⚠️
        </span>
      );
    }

    const currentIdx = steps.findIndex((s) => s.key === status);
    const activeIndex = currentIdx >= 0 ? currentIdx : 0;

    return (
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 max-w-full scrollbar-none text-[10px] font-bold">
        {steps.map((step, idx) => (
          <React.Fragment key={step.key}>
            <span className={`px-2.5 py-1 rounded-full border whitespace-nowrap shrink-0 inline-block transition-all ${
              idx <= activeIndex
                ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/40"
                : "bg-slate-950 text-slate-500 border-slate-800"
            }`}>
              {step.label}
            </span>
            {idx < steps.length - 1 && (
              <span className={`text-xs shrink-0 ${idx < activeIndex ? "text-emerald-400" : "text-slate-700"}`}>➔</span>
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
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">💼 Placement Center & Job Drives</h1>
          <p className="text-xs text-slate-400 mt-1">Apply for campus placement drives, track interview schedules, and manage official offer letters.</p>
        </div>

        <div className="p-3 bg-slate-950 border border-slate-800 rounded-2xl text-xs flex items-center gap-3">
          <span className="text-slate-400 font-medium">Active Resume Attached:</span>
          {activeResume ? (
            <span className="text-emerald-400 font-bold">✅ {activeResume.file_name} (v{activeResume.version_number})</span>
          ) : (
            <span className="text-amber-400 font-bold">⚠️ Default Profile</span>
          )}
        </div>
      </div>

      {/* Applications Track Roster */}
      {myApplications.length > 0 && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-300 uppercase tracking-wider">🎯 My Active Applications ({myApplications.length})</h2>
          
          <div className="space-y-3">
            {myApplications.map((app) => (
              <div key={app.id} className="p-5 bg-slate-950 rounded-2xl border border-slate-800 space-y-3">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                  <div>
                    <h3 className="text-md font-bold text-white">{app.company_name}</h3>
                    <p className="text-xs text-slate-400">{app.role_title} • Package: <strong className="text-emerald-400">{app.package_lpa} LPA</strong></p>
                  </div>
                  <span className="text-xs text-slate-500 font-mono">Applied: {app.applied_at}</span>
                </div>

                <div className="pt-2 border-t border-slate-900 flex flex-col md:flex-row md:items-center justify-between gap-3">
                  {renderStatusPipeline(app)}

                  {/* Interview Date Alert */}
                  {app.interview_date && (
                    <div className="px-3 py-1.5 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-300 text-xs font-bold">
                      🗓️ Interview: {app.interview_date}
                    </div>
                  )}

                  {/* Offer Letter Actions */}
                  {app.offer_letter_url && (
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => downloadFile(app.offer_letter_url, `${app.company_name}_Offer_Letter.pdf`)}
                        className="px-3 py-1.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 text-xs font-bold transition-all cursor-pointer"
                      >
                        📄 Download Offer PDF
                      </button>

                      {app.status === "offer_released" && (
                        <>
                          <button
                            type="button"
                            disabled={actionLoadingId === app.id}
                            onClick={() => handleAcceptOffer(app.id, app.company_name)}
                            className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all cursor-pointer"
                          >
                            🎉 Accept Offer
                          </button>
                          <button
                            type="button"
                            disabled={actionLoadingId === app.id}
                            onClick={() => handleDeclineOffer(app.id, app.company_name)}
                            className="px-3 py-1.5 rounded-xl bg-red-950/60 hover:bg-red-900/80 text-red-300 border border-red-500/30 text-xs font-bold transition-all cursor-pointer"
                          >
                            Decline
                          </button>
                        </>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Available Placement Drives */}
      <div className="space-y-4">
        <h2 className="text-sm font-bold text-slate-300 uppercase tracking-wider">🏢 Campus Placement Drives</h2>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
            <div className="h-64 bg-slate-900/40 border border-slate-800 rounded-3xl" />
            <div className="h-64 bg-slate-900/40 border border-slate-800 rounded-3xl" />
          </div>
        ) : drives.length === 0 ? (
          <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
            <span className="text-4xl">💼</span>
            <h3 className="text-lg font-bold text-white">No Placement Drives Active</h3>
            <p className="text-xs text-slate-400">Check back soon for new placement opportunities.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {drives.map((d: any) => (
              <div key={d.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 flex flex-col justify-between hover:border-slate-700 transition-all">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-extrabold text-white">{d.company_name}</h3>
                    <span className="text-xs font-bold px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                      {d.package_lpa} LPA
                    </span>
                  </div>

                  <div>
                    <h4 className="text-sm font-bold text-slate-300">{d.role_title}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">📍 {d.location || "Remote / Hybrid"}</p>
                  </div>

                  <p className="text-xs text-slate-400 line-clamp-2">{d.description || "Campus placement opportunity."}</p>
                </div>

                {d.jd_url && (
                  <button
                    type="button"
                    onClick={() => downloadFile(d.jd_url, d.jd_file_name || `${d.company_name}_JD.pdf`)}
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-semibold transition-all cursor-pointer w-full"
                  >
                    <span>📄 Download Job Description (PDF)</span>
                  </button>
                )}

                <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
                  <div className="text-[11px] text-slate-500 font-mono">
                    Min CGPA: <strong className="text-slate-300">{d.min_cgpa}</strong> | Min Score: <strong className="text-slate-300">{d.min_verification_score}</strong>
                  </div>

                  {d.has_applied ? (
                    <span className="text-xs font-bold text-emerald-400 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
                      Applied ✅
                    </span>
                  ) : d.is_eligible ? (
                    <button
                      onClick={() => handleOpenApplyModal(d)}
                      className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-950/40 cursor-pointer"
                    >
                      Apply Now 🚀
                    </button>
                  ) : (
                    <span className="text-xs font-bold text-slate-500 px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800">
                      Not Eligible 🔒
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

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
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold cursor-pointer"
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
