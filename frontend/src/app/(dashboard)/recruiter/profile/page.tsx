"use client";

import { useEffect, useState } from "react";
import { api, getImageUrl, getFileUrl } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

const STATUS_BADGES: Record<string, string> = {
  verified: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  under_review: "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
  pending: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  rejected: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  suspended: "bg-red-900/40 text-red-300 border-red-500/40",
};

const ROLE_LABELS: Record<string, string> = {
  company_admin: "Company Admin",
  hiring_manager: "Hiring Manager",
  interviewer: "Interviewer",
};

export default function CompanyProfile() {
  const { token } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isEditing, setIsEditing] = useState(false);
  const [msg, setMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [uploadingLogo, setUploadingLogo] = useState(false);

  const [formData, setFormData] = useState({
    name: "",
    industry: "",
    website: "",
    headquarters_city: "",
    headquarters_state: "",
    headquarters_country: "India",
    company_size: "",
    founded_year: "",
    linkedin_url: "",
    contact_email: "",
    contact_phone: "",
    description: "",
  });

  // Verification doc upload state
  const [docTitle, setDocTitle] = useState("");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [uploadingDoc, setUploadingDoc] = useState(false);

  // Team invite state
  const [showInvite, setShowInvite] = useState(false);
  const [memberForm, setMemberForm] = useState({
    full_name: "",
    email: "",
    password: "",
    company_role: "interviewer",
    designation: "",
    department: "",
  });
  const [savingMember, setSavingMember] = useState(false);

  const fetchProfile = async () => {
    try {
      const [data, docList] = await Promise.all([
        api.getCompanyProfile(),
        api.getCompanyDocuments().catch(() => []),
      ]);
      setProfile(data);
      setDocs(Array.isArray(docList) ? docList : []);
      setFormData({
        name: data?.name || "",
        industry: data?.industry || "",
        website: data?.website || "",
        headquarters_city: data?.headquarters_city || "",
        headquarters_state: data?.headquarters_state || "",
        headquarters_country: data?.headquarters_country || "India",
        company_size: data?.company_size || "",
        founded_year: data?.founded_year ? String(data.founded_year) : "",
        linkedin_url: data?.linkedin_url || "",
        contact_email: data?.contact_email || "",
        contact_phone: data?.contact_phone || "",
        description: data?.description || "",
      });
    } catch (error) {
      console.error("Failed to fetch profile:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchProfile();
  }, [token]);

  const isCompanyAdmin = profile?.current_user_company_role === "company_admin";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const payload: any = { ...formData };
      if (payload.founded_year) payload.founded_year = Number(payload.founded_year);
      else delete payload.founded_year;
      await api.updateCompanyProfile(payload);
      setIsEditing(false);
      setMsg({ type: "ok", text: "Company profile saved successfully." });
      fetchProfile();
    } catch (error: any) {
      setMsg({ type: "err", text: error?.message || "Error updating company profile." });
    }
  };

  const handleLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setUploadingLogo(true);
    setMsg(null);
    try {
      await api.uploadCompanyLogo(f);
      setMsg({ type: "ok", text: "Company logo updated." });
      fetchProfile();
    } catch (err: any) {
      setMsg({ type: "err", text: err?.message || "Failed to upload logo." });
    } finally {
      setUploadingLogo(false);
    }
  };

  const handleVerificationDocUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docFile || !docTitle.trim()) return;
    setUploadingDoc(true);
    setMsg(null);
    try {
      await api.uploadCompanyDocumentMultipart(docFile, docTitle.trim(), "Verification Document", "v1.0");
      setDocTitle("");
      setDocFile(null);
      setMsg({ type: "ok", text: "Verification document uploaded securely. Status updated for Super Admin review." });
      fetchProfile();
    } catch (err: any) {
      setMsg({ type: "err", text: err?.message || "Failed to upload verification document." });
    } finally {
      setUploadingDoc(false);
    }
  };

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingMember(true);
    setMsg(null);
    try {
      await api.addCompanyTeamMember(memberForm);
      setMemberForm({ full_name: "", email: "", password: "", company_role: "interviewer", designation: "", department: "" });
      setShowInvite(false);
      setMsg({ type: "ok", text: "Recruiter team member added." });
      fetchProfile();
    } catch (err: any) {
      setMsg({ type: "err", text: err?.message || "Failed to add team member." });
    } finally {
      setSavingMember(false);
    }
  };

  const handleRoleChange = async (memberId: number, companyRole: string) => {
    try {
      await api.updateCompanyTeamMember(memberId, { company_role: companyRole });
      fetchProfile();
    } catch (err: any) {
      setMsg({ type: "err", text: err?.message || "Failed to update role." });
    }
  };

  const handleToggleMemberActive = async (member: any) => {
    try {
      await api.updateCompanyTeamMember(member.id, { is_active: !member.is_active });
      fetchProfile();
    } catch (err: any) {
      setMsg({ type: "err", text: err?.message || "Failed to update team member status." });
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

  const verStatus = profile?.verification_status || (profile?.is_verified ? "verified" : "pending");

  return (
    <div className="p-6 md:p-8 max-w-6xl mx-auto min-h-screen bg-slate-950 text-white space-y-8">
      <div className="flex flex-wrap justify-between items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <span className="text-2xl">🏢</span> Company Profile & Verification
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Your company role: <span className="text-emerald-400 font-semibold">{ROLE_LABELS[profile?.current_user_company_role] || "Recruiter"}</span>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className={`px-3 py-1.5 rounded-full text-xs font-bold uppercase border ${STATUS_BADGES[verStatus] || STATUS_BADGES.pending}`}>
            Verification: {verStatus.replace("_", " ")}
          </span>
          {!isEditing && isCompanyAdmin && (
            <button
              onClick={() => setIsEditing(true)}
              className="px-5 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-sm font-medium transition-colors border border-slate-700 cursor-pointer"
            >
              Edit Profile
            </button>
          )}
        </div>
      </div>

      {msg && (
        <div className={`p-4 rounded-xl border text-xs font-medium ${msg.type === "ok" ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-rose-500/10 border-rose-500/30 text-rose-300"}`}>
          {msg.text}
        </div>
      )}

      {verStatus !== "verified" && (
        <div className="bg-amber-950/30 border border-amber-500/30 p-5 rounded-2xl text-xs text-amber-200 space-y-1">
          <p className="font-bold">Company Verification Required for Publishing & Hiring Actions</p>
          <p className="text-amber-300/80">
            Current status: <span className="uppercase font-bold">{verStatus.replace("_", " ")}</span>. Complete your profile and upload a verification document below so a Super Admin can verify your company.
            {profile?.verification_notes ? ` Reviewer Note: ${profile.verification_notes}` : ""}
          </p>
        </div>
      )}

      {/* Main Profile Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
        <div className="h-28 bg-gradient-to-r from-emerald-900/40 to-teal-900/40 border-b border-slate-800/50" />
        <div className="px-8 pb-8">
          <div className="relative -mt-14 mb-6 flex flex-wrap justify-between items-end gap-4">
            <div className="h-28 w-28 bg-slate-800 rounded-2xl border-4 border-slate-900 flex items-center justify-center text-4xl shadow-lg overflow-hidden">
              {profile?.logo_url ? (
                <img src={getImageUrl(profile.logo_url)} alt="Company Logo" className="w-full h-full object-cover" />
              ) : (
                "🏢"
              )}
            </div>
            {isCompanyAdmin && (
              <label className="px-4 py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-xs font-semibold cursor-pointer transition-colors">
                {uploadingLogo ? "Uploading..." : "📷 Upload Company Logo"}
                <input type="file" accept=".png,.jpg,.jpeg,.webp" onChange={handleLogoUpload} className="hidden" disabled={uploadingLogo} />
              </label>
            )}
          </div>

          {isEditing ? (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Company Name *</label>
                  <input required value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Industry</label>
                  <input value={formData.industry} onChange={(e) => setFormData({ ...formData, industry: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Website</label>
                  <input type="url" value={formData.website} onChange={(e) => setFormData({ ...formData, website: e.target.value })} placeholder="https://company.com" className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Headquarters City</label>
                  <input value={formData.headquarters_city} onChange={(e) => setFormData({ ...formData, headquarters_city: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">State</label>
                  <input value={formData.headquarters_state} onChange={(e) => setFormData({ ...formData, headquarters_state: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Country</label>
                  <input value={formData.headquarters_country} onChange={(e) => setFormData({ ...formData, headquarters_country: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Company Size</label>
                  <select value={formData.company_size} onChange={(e) => setFormData({ ...formData, company_size: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white">
                    <option value="">Select size</option>
                    <option value="1-50">1-50 employees</option>
                    <option value="51-200">51-200 employees</option>
                    <option value="201-500">201-500 employees</option>
                    <option value="501-1000">501-1000 employees</option>
                    <option value="1000+">1000+ employees</option>
                  </select>
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Contact Email</label>
                  <input type="email" value={formData.contact_email} onChange={(e) => setFormData({ ...formData, contact_email: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-400">Contact Phone</label>
                  <input value={formData.contact_phone} onChange={(e) => setFormData({ ...formData, contact_phone: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="space-y-1 md:col-span-3">
                  <label className="text-xs font-medium text-slate-400">About Company</label>
                  <textarea rows={3} value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white resize-none" />
                </div>
              </div>
              <div className="flex justify-end gap-3">
                <button type="button" onClick={() => setIsEditing(false)} className="px-5 py-2 rounded-lg border border-slate-700 text-slate-300 text-xs font-semibold hover:bg-slate-800">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold">Save Changes</button>
              </div>
            </form>
          ) : (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold">{profile?.name || "Company Name"}</h2>
                <p className="text-emerald-400 text-sm font-medium">{profile?.industry || "Industry Not Specified"}</p>
              </div>
              <p className="text-slate-300 text-sm leading-relaxed max-w-3xl">{profile?.description || "No description provided."}</p>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4 pt-5 border-t border-slate-800 text-xs">
                <div>
                  <p className="text-slate-500 mb-1">Website</p>
                  {profile?.website ? (
                    <a href={profile.website} target="_blank" rel="noopener noreferrer" className="text-slate-200 hover:text-emerald-400">{profile.website.replace(/^https?:\/\//, "")}</a>
                  ) : <span className="text-slate-400">N/A</span>}
                </div>
                <div>
                  <p className="text-slate-500 mb-1">Location</p>
                  <p className="text-slate-200">{[profile?.headquarters_city, profile?.headquarters_state, profile?.headquarters_country].filter(Boolean).join(", ") || "N/A"}</p>
                </div>
                <div>
                  <p className="text-slate-500 mb-1">Company Size</p>
                  <p className="text-slate-200">{profile?.company_size || "N/A"}</p>
                </div>
                <div>
                  <p className="text-slate-500 mb-1">Contact Email</p>
                  <p className="text-slate-200">{profile?.contact_email || "N/A"}</p>
                </div>
                <div>
                  <p className="text-slate-500 mb-1">Contact Phone</p>
                  <p className="text-slate-200">{profile?.contact_phone || "N/A"}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Verification Documents */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 md:p-8 shadow-xl space-y-5">
        <div className="flex justify-between items-center">
          <div>
            <h2 className="text-lg font-bold">📜 Verification & Compliance Documents</h2>
            <p className="text-xs text-slate-400">Upload Incorporation Certificate, Tax/GST ID, or HR Authorization Letter (PDF, DOCX, PNG, JPG, WEBP).</p>
          </div>
        </div>
        {isCompanyAdmin && (
          <form onSubmit={handleVerificationDocUpload} className="grid grid-cols-1 md:grid-cols-3 gap-3 items-center">
            <input
              type="text"
              required
              value={docTitle}
              onChange={(e) => setDocTitle(e.target.value)}
              placeholder="Document Title (e.g. Certificate of Incorporation)"
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white"
            />
            <input
              type="file"
              required
              accept=".pdf,.docx,.png,.jpg,.jpeg,.webp"
              onChange={(e) => setDocFile(e.target.files?.[0] || null)}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-300"
            />
            <button type="submit" disabled={uploadingDoc} className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold rounded-lg disabled:opacity-50 cursor-pointer">
              {uploadingDoc ? "Uploading..." : "Upload Verification Document"}
            </button>
          </form>
        )}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {docs.map((d) => (
            <div key={d.id} className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex justify-between items-center gap-2">
              <div className="min-w-0">
                <p className="text-xs font-bold text-white truncate">{d.title}</p>
                <p className="text-[11px] text-slate-400">{d.document_type} • {(d.file_size_bytes / 1024).toFixed(0)} KB</p>
              </div>
              <a href={getFileUrl(d.file_url)} target="_blank" rel="noopener noreferrer" className="text-xs text-emerald-400 hover:underline shrink-0">View</a>
            </div>
          ))}
          {docs.length === 0 && <p className="text-xs text-slate-500 col-span-full">No verification documents uploaded yet.</p>}
        </div>
      </div>

      {/* Team Members Management */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 md:p-8 shadow-xl space-y-6">
        <div className="flex justify-between items-center">
          <div>
            <h2 className="text-lg font-bold">👥 Recruiter Team & Role Permissions</h2>
            <p className="text-xs text-slate-400">Company Admins manage settings & team; Hiring Managers manage jobs/offers; Interviewers evaluate candidates.</p>
          </div>
          {isCompanyAdmin && (
            <button
              onClick={() => setShowInvite(!showInvite)}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg cursor-pointer"
            >
              {showInvite ? "Cancel" : "➕ Add Team Member"}
            </button>
          )}
        </div>

        {showInvite && isCompanyAdmin && (
          <form onSubmit={handleAddMember} className="p-5 rounded-2xl bg-slate-950 border border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-4">
            <input required placeholder="Full Name" value={memberForm.full_name} onChange={(e) => setMemberForm({ ...memberForm, full_name: e.target.value })} className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white" />
            <input required type="email" placeholder="Work Email" value={memberForm.email} onChange={(e) => setMemberForm({ ...memberForm, email: e.target.value })} className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white" />
            <input required type="password" placeholder="Strong Password (8+ chars, Aa1!)" value={memberForm.password} onChange={(e) => setMemberForm({ ...memberForm, password: e.target.value })} className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white" />
            <select value={memberForm.company_role} onChange={(e) => setMemberForm({ ...memberForm, company_role: e.target.value })} className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white">
              <option value="company_admin">Company Admin</option>
              <option value="hiring_manager">Hiring Manager</option>
              <option value="interviewer">Interviewer</option>
            </select>
            <input placeholder="Designation (e.g. Senior Engineer)" value={memberForm.designation} onChange={(e) => setMemberForm({ ...memberForm, designation: e.target.value })} className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white" />
            <button type="submit" disabled={savingMember} className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg disabled:opacity-50 cursor-pointer">
              {savingMember ? "Creating..." : "Create Team Seat"}
            </button>
          </form>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {profile?.team_members?.length > 0 ? (
            profile.team_members.map((member: any) => (
              <div key={member.id} className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-3">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-full bg-slate-800 flex items-center justify-center text-sm font-bold text-emerald-400">
                    {(member.full_name || "R").charAt(0).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="font-medium text-sm text-slate-200 truncate">{member.full_name}</p>
                    <p className="text-[11px] text-slate-400 truncate">{member.email}</p>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${member.is_active ? "bg-emerald-500/15 text-emerald-400" : "bg-rose-500/15 text-rose-400"}`}>
                    {member.is_active ? "Active" : "Inactive"}
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-900 text-xs">
                  <span className="text-slate-400">{member.designation || "Team Member"}</span>
                  {isCompanyAdmin && !member.is_primary_contact ? (
                    <div className="flex items-center gap-2">
                      <select
                        value={member.company_role}
                        onChange={(e) => handleRoleChange(member.id, e.target.value)}
                        className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-[11px] text-emerald-300"
                      >
                        <option value="company_admin">Admin</option>
                        <option value="hiring_manager">Hiring Mgr</option>
                        <option value="interviewer">Interviewer</option>
                      </select>
                      <button
                        onClick={() => handleToggleMemberActive(member)}
                        className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px] text-slate-300 hover:text-white cursor-pointer"
                      >
                        {member.is_active ? "Disable" : "Enable"}
                      </button>
                    </div>
                  ) : (
                    <span className="text-emerald-400 font-semibold">{ROLE_LABELS[member.company_role] || member.company_role}</span>
                  )}
                </div>
              </div>
            ))
          ) : (
            <div className="col-span-full py-8 text-center text-slate-500 text-sm">No team members found.</div>
          )}
        </div>
      </div>
    </div>
  );
}
