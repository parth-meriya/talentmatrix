"use client";

import React, { useState, useEffect } from "react";
import { api, getFileUrl, downloadFile } from "@/services/api";

export default function InstitutePlacementsPage() {
  const [drives, setDrives] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingDriveId, setEditingDriveId] = useState<number | null>(null);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Drive form state
  const [formData, setFormData] = useState({
    company_name: "",
    title: "",
    role_title: "",
    package_lpa: 12.5,
    location: "Hybrid / Remote",
    min_cgpa: 7.5,
    min_verification_score: 70.0,
    description: "",
    deadline: "",
    jd_url: "",
    jd_file_name: ""
  });
  const [uploadingJD, setUploadingJD] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Applicant Drawer Modal States
  const [selectedDriveForApplicants, setSelectedDriveForApplicants] = useState<any>(null);
  const [applicants, setApplicants] = useState<any[]>([]);
  const [loadingApplicants, setLoadingApplicants] = useState(false);
  const [updatingAppId, setUpdatingAppId] = useState<number | null>(null);

  useEffect(() => {
    fetchDrives();
  }, []);

  const fetchDrives = async () => {
    try {
      setLoading(true);
      const res = await api.getPlacementDrives();
      setDrives(res || []);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load placement drives." });
    } finally {
      setLoading(false);
    }
  };

  const handleOpenCreateModal = () => {
    setEditingDriveId(null);
    setFormData({
      company_name: "",
      title: "",
      role_title: "",
      package_lpa: 12.5,
      location: "Hybrid / Remote",
      min_cgpa: 7.5,
      min_verification_score: 70.0,
      description: "",
      deadline: "",
      jd_url: "",
      jd_file_name: ""
    });
    setModalOpen(true);
  };

  const handleOpenEditModal = (drive: any) => {
    setEditingDriveId(drive.id);
    let parsedDeadline = "";
    if (drive.deadline && drive.deadline !== "Open") {
      parsedDeadline = drive.deadline.split("T")[0].split(" ")[0];
    }
    setFormData({
      company_name: drive.company_name || "",
      title: drive.title || "",
      role_title: drive.role_title || "",
      package_lpa: drive.package_lpa || 0,
      location: drive.location || "Hybrid / Remote",
      min_cgpa: drive.min_cgpa || 0,
      min_verification_score: drive.min_verification_score || 0,
      description: drive.description || "",
      deadline: parsedDeadline,
      jd_url: drive.jd_url || "",
      jd_file_name: drive.jd_file_name || ""
    });
    setModalOpen(true);
  };

  const handleDeleteDrive = async (drive: any) => {
    if (!window.confirm(`Are you sure you want to delete the placement drive for ${drive.company_name}? This action cannot be undone.`)) {
      return;
    }
    try {
      await api.deletePlacementDrive(drive.id);
      setMessage({ type: "success", text: `Placement drive for ${drive.company_name} deleted successfully.` });
      await fetchDrives();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to delete placement drive." });
    }
  };

  const handleJDUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      alert("Invalid file format. Job Description must be in PDF format (.pdf).");
      return;
    }
    setUploadingJD(true);
    try {
      const res = await api.uploadDriveJD(file);
      setFormData((prev) => ({
        ...prev,
        jd_url: res.jd_url,
        jd_file_name: res.jd_file_name
      }));
    } catch (err: any) {
      alert(err.message || "Failed to upload Job Description PDF.");
    } finally {
      setUploadingJD(false);
    }
  };

  const handleSubmitDriveForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      if (editingDriveId) {
        await api.updatePlacementDrive(editingDriveId, formData);
        setMessage({ type: "success", text: `Placement Drive for ${formData.company_name} updated successfully!` });
      } else {
        await api.createPlacementDrive(formData);
        setMessage({ type: "success", text: `Placement Drive for ${formData.company_name} published successfully!` });
      }
      setModalOpen(false);
      await fetchDrives();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Operation failed." });
    } finally {
      setSubmitting(false);
    }
  };

  const handleOpenApplicantsDrawer = async (drive: any) => {
    setSelectedDriveForApplicants(drive);
    setLoadingApplicants(true);
    try {
      const list = await api.getDriveApplicants(drive.id);
      setApplicants(list || []);
    } catch (err: any) {
      alert("Failed to load applicants list.");
    } finally {
      setLoadingApplicants(false);
    }
  };

  const handleUpdateStatus = async (appId: number, newStatus: string) => {
    setUpdatingAppId(appId);
    try {
      await api.updateApplicationStatus(appId, { status: newStatus });
      const updatedList = await api.getDriveApplicants(selectedDriveForApplicants.id);
      setApplicants(updatedList || []);
      fetchDrives();
    } catch (err: any) {
      alert(err.message || "Failed to update application status.");
    } finally {
      setUpdatingAppId(null);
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

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">💼 Placement Center & Recruitment Manager</h1>
          <p className="text-xs text-slate-400 mt-1">Publish & edit campus recruitment drives, set application deadlines, attach PDF JDs, inspect applicant scores, and advance candidates.</p>
        </div>
        <button
          onClick={handleOpenCreateModal}
          className="px-6 py-3 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer flex items-center gap-2"
        >
          <span>➕ Publish Drive</span>
        </button>
      </div>

      {/* Placement Drives Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          <div className="h-64 bg-slate-800/40 rounded-3xl" />
          <div className="h-64 bg-slate-800/40 rounded-3xl" />
        </div>
      ) : drives.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800/80 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">💼</span>
          <h3 className="text-lg font-bold text-white">No Active Placement Drives</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto">Publish your first recruitment drive to notify eligible student candidates across departments.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {drives.map((d: any) => (
            <div key={d.id} className="bg-slate-900/60 border border-slate-800 hover:border-slate-700 rounded-3xl p-6 space-y-4 transition-all flex flex-col justify-between shadow-xl relative group">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                    {d.package_lpa} LPA
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] text-slate-400 font-semibold bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800">
                      📅 {d.deadline && d.deadline !== "Open" ? d.deadline : "Open Deadline"}
                    </span>
                  </div>
                </div>

                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-lg font-bold text-white">{d.company_name}</h3>
                    <p className="text-xs font-medium text-emerald-400 mt-0.5">{d.role_title}</p>
                  </div>

                  {/* Edit & Delete Action Buttons */}
                  <div className="flex items-center gap-1.5 bg-slate-950 p-1.5 rounded-xl border border-slate-800">
                    <button
                      onClick={() => handleOpenEditModal(d)}
                      title="Edit Placement Drive"
                      className="p-1.5 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-emerald-400 transition-all text-xs font-bold cursor-pointer"
                    >
                      ✏️ Edit
                    </button>
                    <span className="text-slate-800">|</span>
                    <button
                      onClick={() => handleDeleteDrive(d)}
                      title="Delete Placement Drive"
                      className="p-1.5 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-red-400 transition-all text-xs font-bold cursor-pointer"
                    >
                      🗑️
                    </button>
                  </div>
                </div>

                <p className="text-xs text-slate-400 line-clamp-2">{d.title}</p>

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

              <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
                <button
                  onClick={() => handleOpenApplicantsDrawer(d)}
                  className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition-all cursor-pointer flex items-center gap-1.5"
                >
                  <span>👥 Applicants ({d.applicant_count})</span>
                </button>
                <span className="text-xs font-bold text-emerald-400">Active ●</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Applicant Management Drawer / Modal */}
      {selectedDriveForApplicants && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-4xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-bold text-white">👥 Applicants Roster: {selectedDriveForApplicants.company_name}</h3>
                <p className="text-xs text-slate-400 mt-0.5">{selectedDriveForApplicants.role_title} ({selectedDriveForApplicants.package_lpa} LPA)</p>
              </div>
              <button onClick={() => setSelectedDriveForApplicants(null)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            {loadingApplicants ? (
              <div className="py-12 text-center text-xs text-slate-400">Loading candidate roster...</div>
            ) : applicants.length === 0 ? (
              <div className="py-12 text-center text-xs text-slate-500">No student applications submitted yet for this drive.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-950 text-slate-400 uppercase font-bold tracking-wider border-b border-slate-800">
                      <th className="py-3.5 px-4">Student Candidate</th>
                      <th className="py-3.5 px-4">Verification Badge</th>
                      <th className="py-3.5 px-4">Resume Version</th>
                      <th className="py-3.5 px-4">Pipeline Status</th>
                      <th className="py-3.5 px-4 text-right">Advance Stage</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {applicants.map((app: any) => (
                      <tr key={app.id} className="hover:bg-slate-800/30 text-slate-300 font-medium">
                        <td className="py-4 px-4">
                          <strong className="text-white block">{app.student_name}</strong>
                          <span className="text-[10px] text-slate-400 font-mono">{app.enrollment_number} | CGPA: {app.cgpa}</span>
                        </td>

                        <td className="py-4 px-4">
                          <span className="bg-emerald-500/10 text-emerald-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-emerald-500/30">
                            {app.badge} ({app.overall_score}%)
                          </span>
                        </td>

                        <td className="py-4 px-4">
                          {app.resume_file_url ? (
                            <button
                              type="button"
                              onClick={() => downloadFile(app.resume_file_url, app.resume_file_name || `${app.student_name}_Resume`)}
                              className="text-purple-300 hover:text-purple-200 font-semibold text-[11px] hover:underline cursor-pointer flex items-center gap-1 text-left"
                            >
                              <span>📄 {app.resume_file_name || "Resume"} (v{app.resume_version || 1})</span>
                              <span>📥</span>
                            </button>
                          ) : (
                            <span className="text-slate-500 text-[10px]">Default Profile</span>
                          )}
                        </td>

                        <td className="py-4 px-4 whitespace-nowrap">
                          <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider whitespace-nowrap inline-block ${
                            app.status === "selected" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30" :
                            app.status === "rejected" ? "bg-red-500/10 text-red-400 border border-red-500/30" :
                            app.status === "shortlisted" ? "bg-blue-500/10 text-blue-400 border border-blue-500/30" :
                            app.status === "interview_scheduled" ? "bg-purple-500/10 text-purple-300 border border-purple-500/30" :
                            "bg-slate-800 text-slate-300 border border-slate-700"
                          }`}>
                            {app.status.replace(/_/g, " ")}
                          </span>
                        </td>

                        <td className="py-4 px-4 text-right">
                          <select
                            value={app.status}
                            disabled={updatingAppId === app.id}
                            onChange={(e) => handleUpdateStatus(app.id, e.target.value)}
                            className="bg-slate-950 border border-slate-800 text-slate-200 text-xs rounded-xl px-3 py-1.5 focus:outline-none focus:border-emerald-500 cursor-pointer"
                          >
                            <option value="applied">Applied</option>
                            <option value="shortlisted">Shortlisted</option>
                            <option value="interview_scheduled">Interview Scheduled</option>
                            <option value="selected">Offered / Selected</option>
                            <option value="rejected">Reject</option>
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Publish / Edit Drive Modal */}
      {modalOpen && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h3 className="text-lg font-bold text-white">
                {editingDriveId ? "✏️ Edit Placement Recruitment Drive" : "💼 Create Placement Recruitment Drive"}
              </h3>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleSubmitDriveForm} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Company Name</label>
                  <input
                    type="text"
                    value={formData.company_name}
                    onChange={(e) => setFormData({ ...formData, company_name: e.target.value })}
                    placeholder="e.g. Google, Microsoft, TechCorp"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Job Role Title</label>
                  <input
                    type="text"
                    value={formData.role_title}
                    onChange={(e) => setFormData({ ...formData, role_title: e.target.value })}
                    placeholder="e.g. Software Engineer"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Package (LPA)</label>
                  <input
                    type="number"
                    step="0.5"
                    value={formData.package_lpa}
                    onChange={(e) => setFormData({ ...formData, package_lpa: parseFloat(e.target.value) })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Min CGPA Filter</label>
                  <input
                    type="number"
                    step="0.1"
                    value={formData.min_cgpa}
                    onChange={(e) => setFormData({ ...formData, min_cgpa: parseFloat(e.target.value) })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Drive Title / Heading</label>
                  <input
                    type="text"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    placeholder="e.g. 2026 Campus Placement Drive"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>

                {/* Application Deadline Date Input */}
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">📅 Application Deadline</label>
                  <input
                    type="date"
                    value={formData.deadline}
                    onChange={(e) => setFormData({ ...formData, deadline: e.target.value })}
                    onClick={(e) => {
                      try {
                        (e.target as HTMLInputElement).showPicker?.();
                      } catch {}
                    }}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500 [color-scheme:dark] cursor-pointer"
                  />
                </div>
              </div>

              {/* PDF JD Upload Field */}
              <div className="p-4 bg-slate-950 border border-slate-800 rounded-2xl space-y-2">
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider">
                  📄 Attach Job Description (PDF Format Only)
                </label>

                {formData.jd_file_name ? (
                  <div className="flex items-center justify-between p-3 bg-purple-950/40 border border-purple-500/30 rounded-xl">
                    <span className="text-xs font-bold text-purple-300">📄 {formData.jd_file_name}</span>
                    <button
                      type="button"
                      onClick={() => setFormData({ ...formData, jd_url: "", jd_file_name: "" })}
                      className="text-xs font-bold text-red-400 hover:underline"
                    >
                      Remove ✕
                    </button>
                  </div>
                ) : (
                  <label className="flex items-center justify-center p-4 border-2 border-dashed border-slate-800 hover:border-purple-500/50 rounded-xl cursor-pointer bg-slate-900 transition-all text-center">
                    <span className="text-xs font-semibold text-slate-300">
                      {uploadingJD ? "Uploading PDF..." : "Click to Upload JD PDF (.pdf)"}
                    </span>
                    <input
                      type="file"
                      accept=".pdf"
                      disabled={uploadingJD}
                      onChange={handleJDUpload}
                      className="hidden"
                    />
                  </label>
                )}
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting || uploadingJD}
                  className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white text-xs font-bold transition-all cursor-pointer"
                >
                  {submitting ? (editingDriveId ? "Saving..." : "Publishing...") : (editingDriveId ? "Save Changes" : "Publish Drive")}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
