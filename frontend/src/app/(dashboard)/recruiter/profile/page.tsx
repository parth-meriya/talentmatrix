"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function CompanyProfile() {
  const { token } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    industry: "",
    website: "",
    headquarters: "",
    size: "",
    description: ""
  });

  const fetchProfile = async () => {
    try {
      const data = await api.getCompanyProfile();
      setProfile(data);
      setFormData({
        name: data?.name || "",
        industry: data?.industry || "",
        website: data?.website || "",
        headquarters: data?.headquarters || "",
        size: data?.size || "",
        description: data?.description || ""
      });
    } catch (error) {
      console.error("Failed to fetch profile:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchProfile();
    }
  }, [token]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateCompanyProfile(formData);
      setIsEditing(false);
      fetchProfile();
    } catch (error) {
      console.error("Error updating profile:", error);
    }
  };

  if (loading) {
    return (
      <div className="p-8 max-w-5xl mx-auto min-h-screen bg-slate-950 space-y-8">
        <div className="h-64 bg-slate-900 rounded-3xl animate-pulse" />
        <div className="h-48 bg-slate-900 rounded-3xl animate-pulse" />
      </div>
    );
  }

  return (
    <div className="p-8 max-w-5xl mx-auto min-h-screen bg-slate-950 text-white space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold flex items-center gap-3">
          <span className="text-2xl">🏢</span> Company Profile
        </h1>
        {!isEditing && (
          <button 
            onClick={() => setIsEditing(true)}
            className="px-5 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-sm font-medium transition-colors border border-slate-700 hover:border-slate-600"
          >
            Edit Profile
          </button>
        )}
      </div>

      {/* Main Profile Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
        <div className="h-32 bg-gradient-to-r from-emerald-900/40 to-teal-900/40 border-b border-slate-800/50" />
        <div className="px-8 pb-8">
          <div className="relative -mt-16 mb-6 flex justify-between items-end">
            <div className="h-32 w-32 bg-slate-800 rounded-2xl border-4 border-slate-900 flex items-center justify-center text-4xl shadow-lg overflow-hidden">
              {profile?.logo ? (
                <img src={profile.logo} alt="Company Logo" className="w-full h-full object-cover" />
              ) : (
                "🏢"
              )}
            </div>
          </div>

          {isEditing ? (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-400">Company Name</label>
                  <input required value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-400">Industry</label>
                  <input value={formData.industry} onChange={e => setFormData({...formData, industry: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-400">Website</label>
                  <input type="url" value={formData.website} onChange={e => setFormData({...formData, website: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-400">Headquarters</label>
                  <input value={formData.headquarters} onChange={e => setFormData({...formData, headquarters: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white" />
                </div>
                <div className="space-y-2 md:col-span-2">
                  <label className="text-sm font-medium text-slate-400">Company Size</label>
                  <select value={formData.size} onChange={e => setFormData({...formData, size: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white">
                    <option value="">Select size</option>
                    <option value="1-10">1-10 employees</option>
                    <option value="11-50">11-50 employees</option>
                    <option value="51-200">51-200 employees</option>
                    <option value="201-500">201-500 employees</option>
                    <option value="501-1000">501-1000 employees</option>
                    <option value="1000+">1000+ employees</option>
                  </select>
                </div>
                <div className="space-y-2 md:col-span-2">
                  <label className="text-sm font-medium text-slate-400">About Company</label>
                  <textarea rows={4} value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 focus:outline-none focus:border-emerald-500 text-white resize-none" />
                </div>
              </div>
              
              <div className="flex justify-end gap-3 pt-4">
                <button type="button" onClick={() => setIsEditing(false)} className="px-5 py-2.5 rounded-lg border border-slate-700 text-slate-300 hover:bg-slate-800 transition-colors">
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium transition-colors">
                  Save Changes
                </button>
              </div>
            </form>
          ) : (
            <div className="space-y-8">
              <div>
                <h2 className="text-3xl font-bold mb-2">{profile?.name || "Company Name"}</h2>
                <p className="text-emerald-400 font-medium">{profile?.industry || "Industry Not Specified"}</p>
              </div>
              
              <p className="text-slate-300 leading-relaxed max-w-3xl">
                {profile?.description || "No description provided."}
              </p>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-6 pt-6 border-t border-slate-800">
                <div>
                  <p className="text-sm text-slate-500 mb-1">Website</p>
                  <a href={profile?.website} target="_blank" rel="noopener noreferrer" className="text-slate-200 hover:text-emerald-400 transition-colors">
                    {profile?.website?.replace(/^https?:\/\//, '') || "N/A"}
                  </a>
                </div>
                <div>
                  <p className="text-sm text-slate-500 mb-1">Headquarters</p>
                  <p className="text-slate-200">{profile?.headquarters || "N/A"}</p>
                </div>
                <div>
                  <p className="text-sm text-slate-500 mb-1">Company Size</p>
                  <p className="text-slate-200">{profile?.size || "N/A"}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Team Members */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-8 shadow-xl">
        <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
          <span>👥</span> Recruiter Team
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {profile?.team_members?.length > 0 ? (
            profile.team_members.map((member: any, i: number) => (
              <div key={i} className="flex items-center gap-4 p-4 rounded-2xl bg-slate-950 border border-slate-800">
                <div className="h-12 w-12 rounded-full bg-slate-800 flex items-center justify-center text-lg">
                  {member.name?.charAt(0) || "👤"}
                </div>
                <div>
                  <p className="font-medium text-slate-200">{member.name}</p>
                  <p className="text-sm text-emerald-500">{member.designation}</p>
                </div>
              </div>
            ))
          ) : (
            <div className="col-span-full py-8 text-center text-slate-500">
              No team members found.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
