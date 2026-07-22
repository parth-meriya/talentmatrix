"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";

export default function InstitutePlacementsPage() {
  const [drives, setDrives] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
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
    deadline: ""
  });
  const [submitting, setSubmitting] = useState(false);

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

  const handleCreateDrive = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      await api.createPlacementDrive(formData);
      setMessage({ type: "success", text: `Placement Drive for ${formData.company_name} published successfully!` });
      setModalOpen(false);
      setFormData({
        company_name: "",
        title: "",
        role_title: "",
        package_lpa: 12.5,
        location: "Hybrid / Remote",
        min_cgpa: 7.5,
        min_verification_score: 70.0,
        description: "",
        deadline: ""
      });
      await fetchDrives();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to create placement drive." });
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
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">💼 Placement Drives & Recruitment Pipeline</h1>
          <p className="text-xs text-slate-400 mt-1">Publish campus recruitment drives, set eligibility filters, and track candidate applications.</p>
        </div>
        <button
          onClick={() => setModalOpen(true)}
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
            <div key={d.id} className="bg-slate-900/60 border border-slate-800 hover:border-emerald-500/40 rounded-3xl p-6 space-y-4 transition-all flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                    {d.package_lpa} LPA
                  </span>
                  <span className="text-[11px] text-slate-500 font-mono">Deadline: {d.deadline}</span>
                </div>
                <div>
                  <h3 className="text-lg font-bold text-white">{d.company_name}</h3>
                  <p className="text-xs font-medium text-emerald-400 mt-0.5">{d.role_title}</p>
                </div>
                <p className="text-xs text-slate-400 line-clamp-2">{d.title}</p>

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
                <span className="text-xs font-semibold text-slate-400">
                  👥 {d.applicant_count} Applicants
                </span>
                <span className="text-xs font-bold text-emerald-400">Active ●</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Publish Drive Modal */}
      {modalOpen && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h3 className="text-lg font-bold text-white">💼 Create Placement Recruitment Drive</h3>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleCreateDrive} className="space-y-4">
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

              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Drive Title</label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  placeholder="e.g. 2026 Campus Placement Drive"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                  required
                />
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
                  disabled={submitting}
                  className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white text-xs font-bold"
                >
                  {submitting ? "Publishing..." : "Publish Drive"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
