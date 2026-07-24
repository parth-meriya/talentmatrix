"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function StudentProfilePage() {
  const { token } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Edit fields
  const [editing, setEditing] = useState(false);
  const [fullName, setFullName] = useState("");
  const [cgpa, setCgpa] = useState("");

  const fetchProfileData = async () => {
    try {
      setLoading(true);
      const profileData = await api.getStudentProfile();
      const recData = await api.getPlacementRecommendations();
      setProfile(profileData);
      setRecommendations(recData);
      setFullName(profileData.full_name);
      setCgpa(profileData.current_cgpa.toString());
    } catch (err: any) {
      setError(err.message || "Failed to load profile.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchProfileData();
    }
  }, [token]);

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const updated = await api.updateStudentProfile(
        { full_name: fullName, current_cgpa: parseFloat(cgpa) }
      );
      setProfile(updated);
      setEditing(false);
    } catch (err: any) {
      alert(err.message || "Failed to update profile.");
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="h-64 bg-slate-800 rounded md:col-span-2" />
          <div className="h-64 bg-slate-800 rounded" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-rose-500/10 border border-rose-500/20 text-rose-300 p-4 rounded-xl">
        Error: {error}
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">Student Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">Manage profile parameters, view placement recommendations.</p>
        </div>
        {!editing ? (
          <button
            onClick={() => setEditing(true)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold rounded-lg transition-all"
          >
            ✏️ Edit Profile
          </button>
        ) : (
          <button
            onClick={() => setEditing(false)}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-all"
          >
            Cancel
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Profile Card */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
            <h2 className="text-lg font-bold text-white mb-4">Academic Credentials</h2>
            
            {!editing ? (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Full Name</span>
                    <p className="text-sm font-semibold text-slate-100 mt-1">{profile?.full_name}</p>
                  </div>
                  <div>
                    <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Enrollment Number</span>
                    <p className="text-sm font-semibold text-slate-100 mt-1">{profile?.enrollment_number}</p>
                  </div>
                  <div>
                    <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Current CGPA</span>
                    <p className="text-sm font-semibold text-emerald-400 mt-1">{profile?.current_cgpa}</p>
                  </div>
                </div>
              </div>
            ) : (
              <form onSubmit={handleUpdate} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-slate-400 text-xs font-semibold mb-2">Full Name</label>
                    <input
                      type="text"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 text-xs font-semibold mb-2">CGPA</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      max="10"
                      value={cgpa}
                      onChange={(e) => setCgpa(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold rounded-lg transition-all"
                >
                  Save Changes
                </button>
              </form>
            )}
          </div>

          {/* Skills & Projects */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
            <h2 className="text-lg font-bold text-white mb-4">Skills & Projects</h2>
            <div className="space-y-6">
              <div>
                <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Indexed Skills</span>
                <div className="flex flex-wrap gap-2.5 items-center mt-2">
                  {profile?.skills?.map((sk: any) => (
                    <span
                      key={sk.id}
                      className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs px-3 py-1.5 rounded-full font-medium whitespace-nowrap inline-flex items-center gap-1 leading-normal shadow-sm"
                    >
                      {sk.name} ({sk.proficiency})
                    </span>
                  ))}
                  {(!profile?.skills || profile.skills.length === 0) && (
                    <p className="text-xs text-slate-500">No skills listed.</p>
                  )}
                </div>
              </div>

              <div>
                <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Active Projects</span>
                <div className="space-y-3 mt-2">
                  {profile?.projects?.map((pr: any) => (
                    <div key={pr.id} className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                      <h3 className="text-sm font-semibold text-slate-100">{pr.title}</h3>
                      <p className="text-xs text-slate-400 mt-1">{pr.description}</p>
                    </div>
                  ))}
                  {(!profile?.projects || profile.projects.length === 0) && (
                    <p className="text-xs text-slate-500">No projects added.</p>
                  )}
                </div>
              </div>
            </div>
          </div>

        </div>

        {/* AI Recommendations */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md h-fit">
          <h2 className="text-lg font-bold text-white mb-4">🤖 AI Placement Assistant</h2>
          
          <div className="space-y-6">
            <div>
              <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">CGPA Standing</span>
              <p className="text-sm font-semibold text-slate-100 mt-1">{recommendations?.cgpa_standing}</p>
            </div>

            <div>
              <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Recommended Job Roles</span>
              <div className="space-y-2 mt-2">
                {recommendations?.recommended_roles?.map((role: string) => (
                  <div
                    key={role}
                    className="flex items-center gap-2 px-3 py-2 bg-slate-950 rounded-lg border border-slate-800 text-xs text-emerald-400 font-medium"
                  >
                    🎯 {role}
                  </div>
                ))}
              </div>
            </div>

            <div className="border-t border-slate-800 pt-4">
              <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Target Action Items</span>
              <ul className="space-y-2 mt-2">
                {recommendations?.action_items?.map((item: string, idx: number) => (
                  <li key={idx} className="text-xs text-slate-400 flex gap-2">
                    <span className="text-emerald-500">✔</span> {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
