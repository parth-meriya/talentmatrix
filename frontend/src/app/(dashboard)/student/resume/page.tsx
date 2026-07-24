"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl } from "@/services/api";

export default function StudentResumePage() {
  const [activeResume, setActiveResume] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [verification, setVerification] = useState<any>(null);
  const [verHistory, setVerHistory] = useState<any[]>([]);
  const [studentProfile, setStudentProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Candidate Details Form State
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [rollNumber, setRollNumber] = useState("");
  const [branch, setBranch] = useState("");
  const [division, setDivision] = useState("");
  const [passingYear, setPassingYear] = useState("");

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [resActive, resHistory, verDetails, verHistoryData, profileData] = await Promise.all([
        api.getActiveResume(),
        api.getResumeHistory(),
        api.getVerificationDetails(),
        api.getVerificationHistoryTimeline(),
        api.getStudentProfile()
      ]);
      setActiveResume(resActive);
      setHistory(resHistory || []);
      setVerification(verDetails);
      setVerHistory(verHistoryData || []);
      setStudentProfile(profileData);

      if (profileData) {
        setRollNumber(profileData.roll_number || "");
        setBranch(profileData.branch || profileData.course || "");
        setDivision(profileData.division || "");
        setPassingYear(profileData.passing_year?.toString() || profileData.graduation_year?.toString() || "");
      }
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load resume & verification data." });
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 10 * 1024 * 1024) {
      setMessage({ type: "error", text: "File size exceeds maximum 10MB limit." });
      return;
    }

    setSelectedFile(file);
    setShowUploadModal(true);
  };

  const handleConfirmUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setMessage(null);

    const formData = new FormData();
    formData.append("file", selectedFile);
    if (rollNumber) formData.append("roll_number", rollNumber);
    if (branch) formData.append("branch", branch);
    if (division) formData.append("division", division);
    if (passingYear) formData.append("passing_year", passingYear);

    try {
      const res = await api.uploadResume(formData);
      setMessage({ type: "success", text: res.message || "Resume version & candidate details updated!" });
      setShowUploadModal(false);
      setSelectedFile(null);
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
          <p className="text-xs text-slate-400 mt-1">Manage resume versions, candidate details (Roll No, Branch, Division, Passing Year), and monitor verification scores.</p>
        </div>
        <label className="px-6 py-3 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer flex items-center gap-2 self-start md:self-auto">
          <span>Upload Resume & Update Info 📤</span>
          <input type="file" accept=".pdf,.docx" onChange={handleFileSelect} disabled={uploading} className="hidden" />
        </label>
      </div>

      {/* Candidate Profile Details Quick Card */}
      {studentProfile && (
        <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-slate-950 border border-slate-800/80 p-4 rounded-2xl">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Roll No</span>
            <span className="text-sm font-bold text-white font-mono">{studentProfile.roll_number || "Not Set"}</span>
          </div>

          <div className="bg-slate-950 border border-slate-800/80 p-4 rounded-2xl">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Branch / Course</span>
            <span className="text-sm font-bold text-emerald-400">{studentProfile.branch || studentProfile.course || "Not Set"}</span>
          </div>

          <div className="bg-slate-950 border border-slate-800/80 p-4 rounded-2xl">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Division</span>
            <span className="text-sm font-bold text-purple-400 font-mono">{studentProfile.division || "Not Set"}</span>
          </div>

          <div className="bg-slate-950 border border-slate-800/80 p-4 rounded-2xl">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Passing Year</span>
            <span className="text-sm font-bold text-amber-400 font-mono">{studentProfile.passing_year || studentProfile.graduation_year || "Not Set"}</span>
          </div>
        </div>
      )}

      {/* Main Grid: Score Breakdown & Version History */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Verification Score Card */}
        <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-6">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">Candidate Verification Score</h2>
              <p className="text-[10px] text-slate-400">Automated 100-point algorithm metric</p>
            </div>
            <span className="text-2xl font-black text-emerald-400 font-mono">
              {verification?.overall_score?.toFixed(1) || 0} / 100
            </span>
          </div>

          {/* Breakdown bars */}
          <div className="space-y-4 text-xs">
            <div>
              <div className="flex justify-between text-slate-300 font-medium mb-1">
                <span>Resume Quality (25%)</span>
                <span className="font-mono text-emerald-400">{verification?.resume_quality_score?.toFixed(0)}/100</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-emerald-500 h-full" style={{ width: `${verification?.resume_quality_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-slate-300 font-medium mb-1">
                <span>Profile Completion (20%)</span>
                <span className="font-mono text-emerald-400">{verification?.profile_completion_score?.toFixed(0)}/100</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-emerald-500 h-full" style={{ width: `${verification?.profile_completion_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-slate-300 font-medium mb-1">
                <span>Projects Score (20%)</span>
                <span className="font-mono text-emerald-400">{verification?.project_quality_score?.toFixed(0)}/100</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-emerald-500 h-full" style={{ width: `${verification?.project_quality_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-slate-300 font-medium mb-1">
                <span>Verified Skills (15%)</span>
                <span className="font-mono text-emerald-400">{verification?.skills_score?.toFixed(0)}/100</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-emerald-500 h-full" style={{ width: `${verification?.skills_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-slate-300 font-medium mb-1">
                <span>Assessment Accuracy (20%)</span>
                <span className="font-mono text-emerald-400">{verification?.assessment_score?.toFixed(0)}/100</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-emerald-500 h-full" style={{ width: `${verification?.assessment_score || 0}%` }} />
              </div>
            </div>
          </div>
        </div>

        {/* Resume Versions History Table */}
        <div className="lg:col-span-2 bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-6">
          <h2 className="text-sm font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-4">
            📚 Uploaded Resume Versions & Admin Status
          </h2>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold border-b border-slate-800">
                  <th className="py-3 px-4">Version</th>
                  <th className="py-3 px-4">File Name</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {history.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/30 transition-all font-medium text-slate-300">
                    <td className="py-3.5 px-4 font-bold text-white font-mono">v{item.version_number}</td>
                    <td className="py-3.5 px-4 flex items-center gap-2">
                      <span>📄</span>
                      <span className="truncate max-w-40">{item.file_name}</span>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border whitespace-nowrap inline-block ${
                        item.status === "approved"
                          ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                          : item.status === "rejected"
                          ? "bg-red-500/10 text-red-300 border-red-500/30"
                          : "bg-amber-500/10 text-amber-300 border-amber-500/30"
                      }`}>
                        {item.status.replace(/_/g, " ")}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-mono text-slate-400">{item.created_at?.slice(0, 10)}</td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      <a
                        href={getFileUrl(item.file_url)}
                        target="_blank"
                        rel="noreferrer"
                        className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl font-bold transition-all inline-block"
                      >
                        View 👁️
                      </a>
                      <button
                        onClick={() => handleDeleteVersion(item.id)}
                        className="px-3 py-1.5 bg-red-950/60 hover:bg-red-900 text-red-300 border border-red-500/30 rounded-xl font-bold transition-all"
                      >
                        Delete 🗑️
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Upload Details Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 md:p-8 max-w-md w-full shadow-2xl space-y-6">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="text-lg font-bold text-white">Confirm Resume & Candidate Info</h2>
              <button onClick={() => setShowUploadModal(false)} className="text-slate-400 hover:text-white text-sm font-bold">✕</button>
            </div>

            <form onSubmit={handleConfirmUpload} className="space-y-4 text-xs">
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Selected File</span>
                <span className="text-white font-medium truncate block">{selectedFile?.name}</span>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Roll Number</label>
                  <input
                    type="text"
                    value={rollNumber}
                    onChange={(e) => setRollNumber(e.target.value)}
                    placeholder="e.g. 21CS045"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="text-slate-400 font-bold block mb-1">Division / Sec</label>
                  <input
                    type="text"
                    value={division}
                    onChange={(e) => setDivision(e.target.value)}
                    placeholder="e.g. Div A"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-slate-400 font-bold block mb-1">Branch / Dept</label>
                  <input
                    type="text"
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    placeholder="e.g. Computer Science"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="text-slate-400 font-bold block mb-1">Passing Year</label>
                  <input
                    type="number"
                    value={passingYear}
                    onChange={(e) => setPassingYear(e.target.value)}
                    placeholder="e.g. 2026"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="flex-1 px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl transition-all"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={uploading}
                  className="flex-1 px-4 py-2.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold rounded-xl transition-all shadow-md cursor-pointer"
                >
                  {uploading ? "Uploading..." : "Upload Now 🚀"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
