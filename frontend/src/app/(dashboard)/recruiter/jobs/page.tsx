"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function JobPostsManager() {
  const { token } = useAuth();
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState<any>(null);

  // Form State
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    role_type: "Full-Time",
    department: "",
    location: "",
    is_remote: false,
    salary_min: "",
    salary_max: "",
    skills_required: "",
    min_cgpa: "",
    eligible_branches: "",
    application_deadline: "",
    status: "active"
  });

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const data = await api.getCompanyJobs();
      setJobs(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error("Failed to fetch jobs:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchJobs();
    }
  }, [token]);

  const handleOpenModal = (job: any = null) => {
    if (job) {
      setEditingJob(job);
      setFormData({
        ...job,
        skills_required: job.skills_required?.join(", ") || "",
        eligible_branches: job.eligible_branches?.join(", ") || "",
      });
    } else {
      setEditingJob(null);
      setFormData({
        title: "", description: "", role_type: "Full-Time", department: "", location: "",
        is_remote: false, salary_min: "", salary_max: "", skills_required: "",
        min_cgpa: "", eligible_branches: "", application_deadline: "", status: "active"
      });
    }
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        skills_required: formData.skills_required.split(",").map(s => s.trim()).filter(Boolean),
        eligible_branches: formData.eligible_branches.split(",").map(s => s.trim()).filter(Boolean),
        salary_min: Number(formData.salary_min),
        salary_max: Number(formData.salary_max),
        min_cgpa: Number(formData.min_cgpa)
      };

      if (editingJob) {
        await api.updateJobPost(editingJob.id, payload);
      } else {
        await api.createJobPost(payload);
      }
      setIsModalOpen(false);
      fetchJobs();
    } catch (error) {
      console.error("Error saving job post:", error);
    }
  };

  const handleDelete = async (id: number) => {
    if (confirm("Are you sure you want to delete this job post?")) {
      try {
        await api.deleteJobPost(id);
        fetchJobs();
      } catch (error) {
        console.error("Error deleting job post:", error);
      }
    }
  };

  const statusColors: Record<string, string> = {
    active: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    draft: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    paused: "bg-yellow-500/10 text-yellow-500 border-yellow-500/20",
    closed: "bg-slate-500/10 text-slate-400 border-slate-500/20"
  };

  return (
    <div className="p-8 max-w-7xl mx-auto min-h-screen bg-slate-950 text-white">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold flex items-center gap-3">
          <span className="text-2xl">💼</span> Job Posts
        </h1>
        <button 
          onClick={() => handleOpenModal()}
          className="bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white px-6 py-2.5 rounded-lg font-medium transition-all shadow-lg shadow-emerald-500/20 hover:shadow-emerald-500/40"
        >
          + Create Job Post
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-64 bg-slate-900 rounded-2xl border border-slate-800 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {jobs.map(job => (
            <div key={job.id} className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl hover:border-slate-700 transition-colors flex flex-col group">
              <div className="flex justify-between items-start mb-4">
                <span className={`px-2.5 py-1 rounded-full text-xs font-medium border ${statusColors[job.status?.toLowerCase()] || statusColors.closed}`}>
                  {job.status || 'Unknown'}
                </span>
                <span className="bg-slate-800 text-slate-300 text-xs px-2.5 py-1 rounded-md font-medium">
                  {job.role_type}
                </span>
              </div>
              
              <h3 className="text-xl font-semibold mb-2 group-hover:text-emerald-400 transition-colors">{job.title}</h3>
              <p className="text-slate-400 text-sm mb-4 line-clamp-2 flex-grow">{job.description}</p>
              
              <div className="space-y-2 mb-6 text-sm text-slate-300">
                <div className="flex items-center gap-2">
                  <span>📍</span> {job.location} {job.is_remote && "(Remote)"}
                </div>
                <div className="flex items-center gap-2">
                  <span>💰</span> {job.salary_min ? `₹${job.salary_min.toLocaleString()} - ₹${job.salary_max.toLocaleString()}` : 'Not specified'}
                </div>
                <div className="flex items-center gap-2">
                  <span>👥</span> {job.applicant_count || 0} Applicants
                </div>
              </div>

              <div className="flex gap-2 pt-4 border-t border-slate-800/50 mt-auto">
                <button onClick={() => handleOpenModal(job)} className="flex-1 bg-slate-800 hover:bg-slate-700 text-white py-2 rounded-lg text-sm transition-colors">
                  Edit
                </button>
                <button className="flex-1 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-500 py-2 rounded-lg text-sm transition-colors border border-emerald-500/20">
                  Applicants
                </button>
                <button onClick={() => handleDelete(job.id)} className="w-10 flex items-center justify-center bg-rose-500/10 hover:bg-rose-500/20 text-rose-500 rounded-lg transition-colors border border-rose-500/20">
                  🗑️
                </button>
              </div>
            </div>
          ))}
          {jobs.length === 0 && (
             <div className="col-span-full py-12 text-center text-slate-400 bg-slate-900/50 border border-slate-800 border-dashed rounded-3xl">
               <p className="text-4xl mb-4">📭</p>
               <p>No job posts found. Create one to get started!</p>
             </div>
          )}
        </div>
      )}

      {/* Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-3xl max-h-[90vh] overflow-y-auto shadow-2xl">
            <div className="p-6 border-b border-slate-800 flex justify-between items-center sticky top-0 bg-slate-900/90 backdrop-blur z-10">
              <h2 className="text-xl font-bold">{editingJob ? "Edit Job Post" : "Create Job Post"}</h2>
              <button onClick={() => setIsModalOpen(false)} className="text-slate-400 hover:text-white p-2 text-xl">
                ✕
              </button>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Job Title</label>
                  <input required value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>
                
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Role Type</label>
                  <select value={formData.role_type} onChange={e => setFormData({...formData, role_type: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white">
                    <option>Full-Time</option>
                    <option>Internship</option>
                    <option>Contract</option>
                    <option>Part-Time</option>
                  </select>
                </div>

                <div className="space-y-2 md:col-span-2">
                  <label className="text-sm font-medium text-slate-300">Description</label>
                  <textarea required rows={4} value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white resize-none" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Department</label>
                  <input value={formData.department} onChange={e => setFormData({...formData, department: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Location</label>
                  <input required value={formData.location} onChange={e => setFormData({...formData, location: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Min Salary</label>
                  <input type="number" value={formData.salary_min} onChange={e => setFormData({...formData, salary_min: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Max Salary</label>
                  <input type="number" value={formData.salary_max} onChange={e => setFormData({...formData, salary_max: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2 md:col-span-2">
                  <label className="text-sm font-medium text-slate-300">Skills Required (comma separated)</label>
                  <input value={formData.skills_required} onChange={e => setFormData({...formData, skills_required: e.target.value})} placeholder="e.g. React, Node.js, Python" className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Min CGPA</label>
                  <input type="number" step="0.1" value={formData.min_cgpa} onChange={e => setFormData({...formData, min_cgpa: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Deadline</label>
                  <input type="date" value={formData.application_deadline ? formData.application_deadline.split('T')[0] : ''} onChange={e => setFormData({...formData, application_deadline: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white [color-scheme:dark]" />
                </div>
                
                <div className="space-y-2 md:col-span-2">
                  <label className="text-sm font-medium text-slate-300">Eligible Branches (comma separated)</label>
                  <input value={formData.eligible_branches} onChange={e => setFormData({...formData, eligible_branches: e.target.value})} placeholder="e.g. CSE, IT, ECE" className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>

                <div className="flex items-center gap-4 col-span-1">
                  <label className="flex items-center gap-2 cursor-pointer text-sm font-medium text-slate-300">
                    <input type="checkbox" checked={formData.is_remote} onChange={e => setFormData({...formData, is_remote: e.target.checked})} className="w-4 h-4 rounded border-slate-800 bg-slate-950 text-emerald-500 focus:ring-emerald-500/20" />
                    Remote Position
                  </label>
                </div>
                
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-300">Status</label>
                  <select value={formData.status} onChange={e => setFormData({...formData, status: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white">
                    <option value="active">Active</option>
                    <option value="draft">Draft</option>
                    <option value="paused">Paused</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-6 border-t border-slate-800 mt-6 sticky bottom-0 bg-slate-900 pb-2">
                <button type="button" onClick={() => setIsModalOpen(false)} className="px-6 py-2.5 rounded-lg border border-slate-700 text-slate-300 hover:bg-slate-800 transition-colors">
                  Cancel
                </button>
                <button type="submit" className="px-6 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium transition-colors">
                  {editingJob ? "Save Changes" : "Create Post"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
