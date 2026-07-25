"use client";

import React, { useState, useEffect } from "react";
import { api, getImageUrl } from "@/services/api";

interface ProfileViewProps {
  roleFilter?: "student" | "institute_admin" | "super_admin";
}

export default function ProfileView({ roleFilter }: ProfileViewProps) {
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"overview" | "edit" | "statistics" | "security" | "activity" | "notifications">("overview");
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [saving, setSaving] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);

  // Edit form state
  const [formData, setFormData] = useState<any>({});
  
  // Password change state
  const [passwordForm, setPasswordForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [passwordLoading, setPasswordLoading] = useState(false);

  // Delete modal state
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);

  // Activity logs & security overview state
  const [activityLogs, setActivityLogs] = useState<any[]>([]);

  useEffect(() => {
    fetchProfile();
    fetchActivity();
  }, []);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const res = await api.getProfile();
      setProfile(res);
      
      // Initialize edit form data
      setFormData({
        full_name: res.full_name || "",
        username: res.username || "",
        email: res.email || "",
        phone: res.phone || res.role_details?.phone_number || "",
        phone_number: res.phone || res.role_details?.phone_number || "",
        dob: res.role_details?.dob || "",
        gender: res.role_details?.gender || "",
        address: res.role_details?.address || "",
        city: res.role_details?.city || "",
        state: res.role_details?.state || "",
        country: res.role_details?.country || "",
        // Student fields
        enrollment_number: res.role_details?.enrollment_number || "",
        student_id_number: res.role_details?.student_id_number || "",
        course: res.role_details?.course || "",
        semester: res.role_details?.semester || "",
        graduation_year: res.role_details?.graduation_year || 2026,
        current_cgpa: res.role_details?.current_cgpa || 0.0,
        linkedin_url: res.role_details?.linkedin_url || "",
        github_url: res.role_details?.github_url || "",
        portfolio_url: res.role_details?.portfolio_url || "",
        // Institute Admin fields
        employee_id: res.role_details?.employee_id || "",
        designation: res.role_details?.designation || "",
        office_address: res.role_details?.office_address || "",
        institute_name: res.role_details?.institute_name || "",
        institute_code: res.role_details?.institute_code || "",
        institute_website: res.role_details?.institute_website || ""
      });
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load profile data." });
    } finally {
      setLoading(false);
    }
  };

  const fetchActivity = async () => {
    try {
      const logs = await api.getActivityTimeline();
      setActivityLogs(logs || []);
    } catch (err) {
      // Non-blocking
    }
  };

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(false);
    setMessage({ type: "success", text: "Profile updated successfully!" });
    
    // Instant Optimistic Profile State Update (<5ms response time)
    setProfile((prev: any) => ({
      ...prev,
      full_name: formData.full_name || prev?.full_name,
      username: formData.username || prev?.username,
      phone: formData.phone || prev?.phone,
      role_details: {
        ...(prev?.role_details || {}),
        ...formData
      }
    }));

    // Switch tab to Overview instantly
    setActiveTab("overview");

    // Silent background sync
    try {
      await api.updateProfile(formData);
      fetchProfile();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to update profile." });
      fetchProfile();
    }
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>, imageType: "avatar" | "cover" | "logo") => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    const file = files[0];

    // Validate size (<5MB) and file extension
    if (file.size > 5 * 1024 * 1024) {
      setMessage({ type: "error", text: "Image size exceeds maximum 5MB threshold." });
      return;
    }

    const payload = new FormData();
    payload.append("file", file);
    payload.append("image_type", imageType);

    setUploadingImage(true);
    setMessage(null);

    try {
      const res = await api.uploadAvatar(payload);
      setMessage({ type: "success", text: `${imageType.toUpperCase()} updated successfully!` });
      await fetchProfile();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Image upload failed." });
    } finally {
      setUploadingImage(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setMessage({ type: "error", text: "New passwords do not match." });
      return;
    }

    setPasswordLoading(true);
    setMessage(null);
    try {
      await api.changePassword({
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password
      });
      setMessage({ type: "success", text: "Password changed successfully." });
      setPasswordForm({ current_password: "", new_password: "", confirm_password: "" });
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Password change failed." });
    } finally {
      setPasswordLoading(false);
    }
  };

  const handleAccountDelete = async () => {
    if (!deletePassword) return;
    setDeleting(true);
    try {
      await api.deleteAccount(deletePassword);
      window.location.href = "/login";
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Account deletion failed." });
      setDeleting(false);
    }
  };

  const handleNotificationToggle = async (key: string, value: boolean) => {
    const newPrefs = { ...(profile?.notification_preferences || {}), [key]: value };
    setProfile((prev: any) => ({ ...prev, notification_preferences: newPrefs }));
    try {
      await api.updateNotifications(newPrefs);
      setMessage({ type: "success", text: "Notification settings updated." });
    } catch (err: any) {
      setMessage({ type: "error", text: "Failed to save preferences." });
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse p-6">
        <div className="h-48 bg-slate-800/60 rounded-3xl" />
        <div className="h-12 bg-slate-800/40 rounded-xl w-1/2" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="h-64 bg-slate-800/40 rounded-2xl" />
          <div className="h-64 bg-slate-800/40 rounded-2xl md:col-span-2" />
        </div>
      </div>
    );
  }

  const role = profile?.role || "student";
  const roleTitle = role === "super_admin" ? "Super Admin" : role === "institute_admin" ? "Institute Admin" : "Student Candidate";
  const roleBadgeBg = role === "super_admin" ? "bg-amber-500/10 text-amber-400 border-amber-500/30" : role === "institute_admin" ? "bg-blue-500/10 text-blue-400 border-blue-500/30" : "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";

  return (
    <div className="space-y-8 pb-12">
      
      {/* Alert Notification Toast */}
      {message && (
        <div className={`p-4 rounded-2xl border flex items-center justify-between text-sm transition-all ${
          message.type === "success" 
            ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300" 
            : "bg-red-950/40 border-red-500/40 text-red-300"
        }`}>
          <div className="flex items-center gap-3">
            <span>{message.type === "success" ? "✅" : "⚠️"}</span>
            <p className="font-medium">{message.text}</p>
          </div>
          <button onClick={() => setMessage(null)} className="text-xs opacity-70 hover:opacity-100">✕</button>
        </div>
      )}

      {/* Profile Header Banner & Avatar */}
      <div className="relative rounded-3xl overflow-hidden border border-slate-800 bg-slate-900 shadow-2xl">
        {/* Cover Banner */}
        <div className="h-44 md:h-56 bg-gradient-to-r from-emerald-900/40 via-teal-900/40 to-slate-900 relative">
          {profile?.cover_url ? (
            <img src={getImageUrl(profile.cover_url)} alt="Cover Banner" className="w-full h-full object-cover" />
          ) : (
            <div className="w-full h-full bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-900/30 via-slate-900 to-slate-950" />
          )}
          <label className="absolute top-4 right-4 bg-slate-900/80 hover:bg-slate-900 backdrop-blur-md text-xs font-medium text-slate-300 px-3 py-2 rounded-xl border border-slate-700 cursor-pointer transition-all flex items-center gap-2">
            <span>📷 Edit Banner</span>
            <input type="file" accept="image/*" onChange={(e) => handleImageUpload(e, "cover")} className="hidden" />
          </label>
        </div>

        {/* Profile Card Header Info */}
        <div className="px-6 md:px-8 pb-6 pt-0 relative flex flex-col md:flex-row md:items-end justify-between gap-6 -mt-16">
          <div className="flex flex-col md:flex-row items-center md:items-end gap-6 text-center md:text-left">
            {/* Avatar Component */}
            <div className="relative group">
              <div className="h-28 w-28 md:h-36 md:w-36 rounded-3xl bg-slate-800 border-4 border-slate-900 overflow-hidden shadow-2xl flex items-center justify-center text-3xl font-black text-emerald-400">
                {profile?.avatar_url ? (
                  <img src={getImageUrl(profile.avatar_url)} alt={profile.full_name} className="w-full h-full object-cover" />
                ) : (
                  profile?.full_name[0]?.toUpperCase()
                )}
              </div>
              <label className="absolute inset-0 bg-slate-950/70 backdrop-blur-xs rounded-3xl opacity-0 group-hover:opacity-100 flex flex-col items-center justify-center cursor-pointer transition-all text-xs font-semibold text-white gap-1">
                <span>📷 Upload</span>
                <span className="text-[10px] text-slate-300">Max 5MB</span>
                <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => handleImageUpload(e, "avatar")} className="hidden" />
              </label>
              {uploadingImage && (
                <div className="absolute inset-0 bg-slate-950/80 rounded-3xl flex items-center justify-center">
                  <div className="h-6 w-6 border-2 border-emerald-400 border-t-transparent animate-spin rounded-full" />
                </div>
              )}
            </div>

            <div>
              <div className="flex flex-wrap items-center justify-center md:justify-start gap-3 mb-1">
                <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">{profile?.full_name}</h1>
                <span className={`px-3 py-1 rounded-full text-xs font-bold border tracking-wider uppercase ${roleBadgeBg}`}>
                  {roleTitle}
                </span>
                <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-xs px-2.5 py-0.5 rounded-full font-medium">
                  ● Verified Active
                </span>
              </div>
              <p className="text-sm text-slate-400 font-medium flex items-center justify-center md:justify-start gap-2">
                <span>@{profile?.username}</span>
                <span>•</span>
                <span>{profile?.email}</span>
                <span>•</span>
                <span>{profile?.phone}</span>
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Member since {profile?.created_at} • Last active {profile?.last_login}
              </p>
            </div>
          </div>

          <div className="flex items-center justify-center md:justify-end gap-3">
            <button
              onClick={() => setActiveTab("edit")}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
            >
              ✏️ Edit Profile
            </button>
            <button
              onClick={() => setActiveTab("security")}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-semibold transition-all cursor-pointer"
            >
              🔒 Security & Settings
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-2 px-6 border-t border-slate-800 overflow-x-auto">
          {[
            { id: "overview", label: "👤 Profile Overview" },
            { id: "edit", label: "✏️ Edit Details" },
            { id: "statistics", label: "📊 Statistics & Metrics" },
            { id: "security", label: "🛡️ Security & Account" },
            { id: "activity", label: "📜 Activity Log" },
            { id: "notifications", label: "🔔 Notifications" }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`py-4 px-4 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap ${
                activeTab === tab.id
                  ? "border-emerald-400 text-emerald-400"
                  : "border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* TAB CONTENT PANELS */}

      {/* 1. OVERVIEW TAB */}
      {activeTab === "overview" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Left Column: Role Details */}
          <div className="lg:col-span-2 space-y-8">
            
            {/* STUDENT SPECIFIC OVERVIEW */}
            {role === "student" && (
              <>
                {/* Personal & Academic Information Card */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
                  <div className="flex items-center justify-between border-b border-slate-800/80 pb-4">
                    <h3 className="text-lg font-bold text-white flex items-center gap-2">
                      <span>🎓 Academic & Student Identification</span>
                    </h3>
                    <button onClick={() => setActiveTab("edit")} className="text-xs font-semibold text-emerald-400 hover:underline">
                      Edit Info →
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Enrollment Number</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.enrollment_number}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Student ID Number</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.student_id_number}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Institute</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.institute_name}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Department</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.department}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Course / Degree</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.course}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Semester & Graduation Year</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.semester} ({profile?.role_details?.graduation_year})</p>
                    </div>
                  </div>
                </div>

                {/* Personal & Contact Details Card */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    📍 Personal & Contact Details
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Date of Birth</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.dob}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Gender</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.gender}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Address</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.address}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Location</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.city}, {profile?.role_details?.state}, {profile?.role_details?.country}</p>
                    </div>
                  </div>
                </div>

                {/* Skills & Projects List */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    🛠️ Verified Skills & Projects
                  </h3>
                  <div>
                    <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3">Core Skills</p>
                    <div className="flex flex-wrap gap-2.5 items-center">
                      {profile?.role_details?.skills?.map((sk: any, idx: number) => (
                        <span key={idx} className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap inline-flex items-center gap-1 leading-normal shadow-sm">
                          {sk.name} <span className="text-[10px] text-slate-400 font-normal">({sk.proficiency})</span>
                        </span>
                      ))}
                    </div>
                  </div>

                  {profile?.role_details?.projects?.length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3">Key Projects</p>
                      <div className="space-y-3">
                        {profile?.role_details?.projects?.map((pr: any, idx: number) => (
                          <div key={idx} className="p-4 rounded-2xl bg-slate-950 border border-slate-800/80">
                            <h4 className="font-bold text-white text-sm">{pr.title}</h4>
                            {pr.description && <p className="text-xs text-slate-400 mt-1">{pr.description}</p>}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </>
            )}

            {/* INSTITUTE ADMIN SPECIFIC OVERVIEW */}
            {role === "institute_admin" && (
              <>
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    🏫 Institute Administration Information
                  </h3>

                  {/* Official Campus Logo Card */}
                  <div className="bg-slate-950 border border-slate-800 p-5 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="h-16 w-16 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center overflow-hidden shrink-0">
                        {profile?.role_details?.institute_logo ? (
                          <img src={getImageUrl(profile.role_details.institute_logo)} alt="Institute Logo" className="w-full h-full object-contain p-1" />
                        ) : (
                          <span className="text-2xl">🏫</span>
                        )}
                      </div>
                      <div>
                        <h4 className="text-xs font-bold text-white uppercase tracking-wider">Campus Official Logo</h4>
                        <p className="text-[11px] text-slate-400">Official logo displayed on candidate scorecards & placement portals.</p>
                      </div>
                    </div>

                    <label className="bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold px-4 py-2.5 rounded-xl cursor-pointer transition-all flex items-center gap-2 shadow-lg shadow-emerald-950/40 whitespace-nowrap">
                      <span>📷 Upload Logo</span>
                      <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => handleImageUpload(e, "logo")} className="hidden" />
                    </label>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Employee ID</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.employee_id}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Designation</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.designation}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Institute Name</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.institute_name}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Institute Code</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.institute_code}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Official Website</p>
                      <a href={profile?.role_details?.institute_website} target="_blank" rel="noreferrer" className="font-semibold text-emerald-400 hover:underline mt-1 block">
                        {profile?.role_details?.institute_website}
                      </a>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Office Address</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.office_address}</p>
                    </div>
                  </div>
                </div>

                {/* Permissions Matrix */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-4">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    🔐 Administrative Role Permissions
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {profile?.permissions?.map((perm: string, idx: number) => (
                      <div key={idx} className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center gap-3 text-xs font-medium text-slate-300">
                        <span className="text-emerald-400">✔</span>
                        <span className="uppercase tracking-wider font-mono text-[11px]">{perm.replace(/_/g, " ")}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}

            {/* SUPER ADMIN SPECIFIC OVERVIEW */}
            {role === "super_admin" && (
              <>
                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    ⚙️ Platform Super Admin Control Overview
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Admin Role</p>
                      <p className="font-semibold text-amber-400 mt-1">{profile?.role_details?.admin_role}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Root Username</p>
                      <p className="font-semibold text-white mt-1">{profile?.role_details?.username}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Platform Health</p>
                      <p className="font-semibold text-emerald-400 mt-1">{profile?.statistics?.platform_health}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Storage Usage</p>
                      <p className="font-semibold text-white mt-1">{profile?.statistics?.storage_usage}</p>
                    </div>
                  </div>
                </div>

                <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-4">
                  <h3 className="text-lg font-bold text-white border-b border-slate-800/80 pb-4">
                    🛡️ System Master Permissions
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {profile?.permissions?.map((perm: string, idx: number) => (
                      <div key={idx} className="p-3 rounded-xl bg-slate-950 border border-amber-500/20 flex items-center gap-3 text-xs font-medium text-amber-300">
                        <span>⚡</span>
                        <span className="uppercase tracking-wider font-mono text-[11px]">{perm.replace(/_/g, " ")}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}

          </div>

          {/* Right Column: Statistics Sidebar */}
          <div className="space-y-6">
            <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-6">
              <h3 className="text-md font-bold text-white border-b border-slate-800 pb-3 flex items-center justify-between">
                <span>📈 Performance Metrics</span>
              </h3>

              <div className="space-y-4">
                {Object.entries(profile?.statistics || {}).map(([key, val]: [string, any], idx: number) => (
                  <div key={idx} className="p-4 rounded-2xl bg-slate-950 border border-slate-800/80 flex items-center justify-between">
                    <div>
                      <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">{key.replace(/_/g, " ")}</p>
                      <p className="text-xl font-extrabold text-white mt-1">{val}</p>
                    </div>
                    <div className="h-9 w-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 text-xs font-bold">
                      📊
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Social & Portfolio Links */}
            {role === "student" && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4">
                <h3 className="text-md font-bold text-white border-b border-slate-800 pb-3">🌐 Portfolios & Socials</h3>
                <div className="space-y-3 text-xs">
                  {profile?.role_details?.linkedin_url ? (
                    <a href={profile.role_details.linkedin_url} target="_blank" rel="noreferrer" className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between text-blue-400 hover:underline">
                      <span>LinkedIn Profile</span>
                      <span>↗</span>
                    </a>
                  ) : <p className="text-slate-500 text-xs">No LinkedIn added</p>}

                  {profile?.role_details?.github_url ? (
                    <a href={profile.role_details.github_url} target="_blank" rel="noreferrer" className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between text-slate-300 hover:underline">
                      <span>GitHub Profile</span>
                      <span>↗</span>
                    </a>
                  ) : <p className="text-slate-500 text-xs">No GitHub added</p>}
                </div>
              </div>
            )}
          </div>

        </div>
      )}

      {/* 2. EDIT PROFILE TAB */}
      {activeTab === "edit" && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 max-w-4xl mx-auto">
          <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-4 mb-6 flex items-center gap-2">
            <span>✏️ Edit Profile Information</span>
          </h2>

          <form onSubmit={handleProfileSave} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Full Name</label>
                <input
                  type="text"
                  value={formData.full_name || ""}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Username</label>
                <input
                  type="text"
                  value={formData.username || ""}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Account Email</label>
                <input
                  type="email"
                  value={formData.email || ""}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">📱 Mobile / Phone Number</label>
                <input
                  type="tel"
                  value={formData.phone || formData.phone_number || ""}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value, phone_number: e.target.value })}
                  placeholder="e.g. +91 9876543210"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>

              {/* Student fields */}
              {role === "student" && (
                <>
                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Enrollment Number</label>
                    <input
                      type="text"
                      value={formData.enrollment_number || ""}
                      onChange={(e) => setFormData({ ...formData, enrollment_number: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Course / Degree</label>
                    <input
                      type="text"
                      value={formData.course || ""}
                      onChange={(e) => setFormData({ ...formData, course: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Current CGPA</label>
                    <input
                      type="number"
                      step="0.1"
                      value={formData.current_cgpa || 0}
                      onChange={(e) => setFormData({ ...formData, current_cgpa: parseFloat(e.target.value) })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">LinkedIn Profile URL</label>
                    <input
                      type="url"
                      value={formData.linkedin_url || ""}
                      onChange={(e) => setFormData({ ...formData, linkedin_url: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">GitHub Profile URL</label>
                    <input
                      type="url"
                      value={formData.github_url || ""}
                      onChange={(e) => setFormData({ ...formData, github_url: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>
                </>
              )}

              {/* Institute Admin fields */}
              {role === "institute_admin" && (
                <>
                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Employee ID</label>
                    <input
                      type="text"
                      value={formData.employee_id || ""}
                      onChange={(e) => setFormData({ ...formData, employee_id: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Designation</label>
                    <input
                      type="text"
                      value={formData.designation || ""}
                      onChange={(e) => setFormData({ ...formData, designation: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Institute Name</label>
                    <input
                      type="text"
                      value={formData.institute_name || ""}
                      onChange={(e) => setFormData({ ...formData, institute_name: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    />
                  </div>
                </>
              )}
            </div>

            <div className="flex items-center justify-end gap-4 pt-6 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setActiveTab("overview")}
                className="px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40"
              >
                {saving ? "Saving Changes..." : "Save Profile Changes"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* 3. STATISTICS TAB */}
      {activeTab === "statistics" && (
        <div className="space-y-6">
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8">
            <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-4 mb-6">
              📊 Performance Statistics & Analytics Dashboard
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {Object.entries(profile?.statistics || {}).map(([key, val]: [string, any], idx: number) => (
                <div key={idx} className="p-6 rounded-3xl bg-slate-950 border border-slate-800 hover:border-emerald-500/30 transition-all">
                  <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">{key.replace(/_/g, " ")}</p>
                  <p className="text-3xl font-black text-emerald-400 mt-2">{val}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 4. SECURITY & SETTINGS TAB */}
      {activeTab === "security" && (
        <div className="space-y-8 max-w-4xl mx-auto">
          {role === "student" ? (
            <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-4 shadow-xl">
              <div className="flex items-center gap-3 border-b border-slate-800 pb-4">
                <span className="text-2xl">🔒</span>
                <div>
                  <h3 className="text-base font-bold text-white">Password Management Restricted</h3>
                  <p className="text-xs text-slate-400">Institutional Security & Credential Policy</p>
                </div>
              </div>

              <div className="p-5 bg-amber-500/10 border border-amber-500/30 rounded-2xl text-xs text-amber-200 space-y-2">
                <p className="font-bold flex items-center gap-2">
                  <span>⚠️</span>
                  <span>Students cannot change account passwords directly.</span>
                </p>
                <p className="text-slate-300 leading-relaxed">
                  Student login credentials are strictly managed by your college/university Placement Cell. If you need to reset or change your account password, please contact your Institute Administrator.
                </p>
              </div>
            </div>
          ) : (
            /* Password Change Form for Institute Admin / Super Admin */
            <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
              <h3 className="text-lg font-bold text-white border-b border-slate-800 pb-4">
                🔒 Change Account Password
              </h3>

              <form onSubmit={handlePasswordChange} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Current Password</label>
                  <input
                    type="password"
                    value={passwordForm.current_password}
                    onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                    required
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">New Password</label>
                    <input
                      type="password"
                      value={passwordForm.new_password}
                      onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Confirm New Password</label>
                    <input
                      type="password"
                      value={passwordForm.confirm_password}
                      onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500"
                      required
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={passwordLoading}
                  className="px-6 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold cursor-pointer"
                >
                  {passwordLoading ? "Updating Password..." : "Update Password"}
                </button>
              </form>
            </div>
          )}

          {/* Danger Zone: Account Deletion */}
          <div className="bg-red-950/20 border border-red-500/30 rounded-3xl p-6 md:p-8 space-y-4">
            <h3 className="text-lg font-bold text-red-400">⚠️ Danger Zone: Delete Account</h3>
            <p className="text-xs text-slate-400">
              Permanently delete your account and all associated profile, assessment, and resume data. This action cannot be undone.
            </p>
            <button
              onClick={() => setDeleteModalOpen(true)}
              className="px-5 py-2.5 rounded-xl bg-red-600 hover:bg-red-500 text-white text-xs font-bold cursor-pointer"
            >
              Delete Account
            </button>
          </div>
        </div>
      )}

      {/* 5. ACTIVITY LOG TAB */}
      {activeTab === "activity" && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
          <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-4">
            📜 Account Activity Timeline
          </h2>

          <div className="space-y-4">
            {activityLogs.map((log: any, idx: number) => (
              <div key={idx} className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="text-xs font-mono font-bold text-emerald-400">{log.action}</p>
                  <p className="text-sm text-slate-300 mt-1">{log.details}</p>
                </div>
                <span className="text-[11px] text-slate-500">{log.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 6. NOTIFICATIONS TAB */}
      {activeTab === "notifications" && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6 max-w-3xl mx-auto">
          <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-4">
            🔔 Notification Preferences
          </h2>

          <div className="space-y-4">
            {[
              { id: "email_notifications", title: "Email Notifications", desc: "Receive email alerts for test results and placement updates." },
              { id: "sms_notifications", title: "SMS Alerts", desc: "Get real-time text message alerts on mobile." },
              { id: "system_alerts", title: "System Dashboard Alerts", desc: "Show in-app notification banners." },
              { id: "weekly_digest", title: "Weekly Analytics Digest", desc: "Receive weekly summary of student metrics." }
            ].map((item) => {
              const checked = !!profile?.notification_preferences?.[item.id];
              return (
                <div key={item.id} className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <div>
                    <p className="font-bold text-white text-sm">{item.title}</p>
                    <p className="text-xs text-slate-400 mt-1">{item.desc}</p>
                  </div>
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={(e) => handleNotificationToggle(item.id, e.target.checked)}
                    className="h-5 w-5 accent-emerald-500 rounded cursor-pointer"
                  />
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Confirmation Modal for Account Deletion */}
      {deleteModalOpen && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-red-500/40 rounded-3xl max-w-md w-full p-6 space-y-6 shadow-2xl">
            <h3 className="text-lg font-bold text-red-400 flex items-center gap-2">
              <span>⚠️ Confirm Account Deletion</span>
            </h3>
            <p className="text-xs text-slate-300">
              Please enter your password to confirm permanent account deletion.
            </p>
            <input
              type="password"
              placeholder="Enter password to confirm"
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-red-500"
            />
            <div className="flex items-center justify-end gap-3">
              <button
                onClick={() => setDeleteModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleAccountDelete}
                disabled={deleting}
                className="px-5 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white text-xs font-bold"
              >
                {deleting ? "Deleting..." : "Permanently Delete"}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
