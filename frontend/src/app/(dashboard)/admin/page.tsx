"use client";

import React, { useState, useEffect } from "react";
import { api, getImageUrl } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import WeakSkillClusters from "@/components/WeakSkillClusters";

export default function AdminInstitutesPage() {
  const { token } = useAuth();
  const [activeTab, setActiveTab] = useState<"institutes" | "companies" | "company_codes" | "student_search">("institutes");
  const [adminCompanies, setAdminCompanies] = useState<any[]>([]);
  const [companyFilter, setCompanyFilter] = useState<string>("");
  const [institutes, setInstitutes] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  // Global Student Search State
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedInstituteFilter, setSelectedInstituteFilter] = useState<number | "">("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [totalSearchResults, setTotalSearchResults] = useState(0);
  const [searchingStudents, setSearchingStudents] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  // Company Codes State
  const [companyCodes, setCompanyCodes] = useState<any[]>([]);
  const [pendingCodeCount, setPendingCodeCount] = useState(0);
  const [targetCompany, setTargetCompany] = useState("");
  const [generatingCode, setGeneratingCode] = useState(false);
  const [latestGenCode, setLatestGenCode] = useState<string | null>(null);

  // Form states
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [address, setAddress] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminPassword, setAdminPassword] = useState("");
  const [adminName, setAdminName] = useState("");
  const [adminPhone, setAdminPhone] = useState("");
  const [uploadingLogoId, setUploadingLogoId] = useState<number | null>(null);

  // Edit Institute State
  const [editingInstitute, setEditingInstitute] = useState<any | null>(null);
  const [editInstFormData, setEditInstFormData] = useState({
    name: "",
    code: "",
    domain: "",
    website: "",
    address: "",
    city: "",
    state: "",
    country: "",
    subscription_status: "active",
    admin_name: "",
    admin_email: "",
    admin_phone: "",
    admin_password: "",
  });
  const [savingInstitute, setSavingInstitute] = useState(false);

  const handleOpenEditInstituteModal = (inst: any) => {
    setEditingInstitute(inst);
    setEditInstFormData({
      name: inst.name || "",
      code: inst.code || "",
      domain: inst.domain || "",
      website: inst.website || "",
      address: inst.address || "",
      city: inst.city || "",
      state: inst.state || "",
      country: inst.country || "",
      subscription_status: inst.subscription_status || "active",
      admin_name: inst.admin_name || "",
      admin_email: inst.admin_email || "",
      admin_phone: inst.admin_phone || "",
      admin_password: "",
    });
  };

  const handleSaveInstituteEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingInstitute) return;
    setSavingInstitute(true);
    try {
      await api.updateInstitute(editingInstitute.id, editInstFormData);
      alert(`Campus profile '${editInstFormData.name}' updated successfully!`);
      setEditingInstitute(null);
      fetchData();
    } catch (err: any) {
      console.error("Institute update error:", err);
      alert(err.message || "Failed to update institute details.");
    } finally {
      setSavingInstitute(false);
    }
  };

  const handleSearchStudents = async (e?: React.FormEvent, customQuery?: string, customInstituteId?: number | "") => {
    if (e) e.preventDefault();
    setSearchingStudents(true);
    try {
      const queryToUse = customQuery !== undefined ? customQuery : searchQuery;
      const instFilterToUse = customInstituteId !== undefined ? customInstituteId : selectedInstituteFilter;
      const res = await api.searchGlobalStudents(queryToUse, instFilterToUse ? Number(instFilterToUse) : undefined);
      setSearchResults(res.students || []);
      setTotalSearchResults(res.total_results || 0);
      setHasSearched(true);
    } catch (err: any) {
      console.error("Student search error:", err);
      alert(err.message || "Failed to execute student lookup.");
    } finally {
      setSearchingStudents(false);
    }
  };

  useEffect(() => {
    if (activeTab === "student_search") {
      handleSearchStudents(undefined, searchQuery, selectedInstituteFilter);
    }
  }, [activeTab]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const instData = await api.getAllInstitutes();
      const analyticsData = await api.getPlatformAnalytics();
      setInstitutes(instData);
      setAnalytics(analyticsData);
      await fetchCompanyCodes();
      await fetchAdminCompanies();
      await handleSearchStudents(undefined, "", "");
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchAdminCompanies = async (statusFilter: string = companyFilter) => {
    try {
      const res = await api.getAdminCompanies(statusFilter || undefined);
      setAdminCompanies(res.companies || []);
    } catch (err) {
      console.error("Failed to load companies:", err);
    }
  };

  const handleUpdateCompanyVerification = async (companyId: number, statusVal: string) => {
    const notes = statusVal === "rejected" || statusVal === "suspended"
      ? prompt(`Enter ${statusVal} reason (optional):`) || undefined
      : undefined;
    try {
      await api.updateAdminCompanyVerification(companyId, statusVal, notes);
      await fetchAdminCompanies();
      await fetchCompanyCodes();
    } catch (err: any) {
      alert(err.message || "Failed to update company verification.");
    }
  };

  const fetchCompanyCodes = async () => {
    try {
      const res = await api.getCompanyCodes();
      setCompanyCodes(res.codes || []);
      setPendingCodeCount(res.pending_approval_count || 0);
    } catch (err) {
      console.error("Failed to load company codes:", err);
    }
  };

  const handleGenerateCode = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneratingCode(true);
    setLatestGenCode(null);
    try {
      const res = await api.generateCompanyCode({ target_company: targetCompany });
      setLatestGenCode(res.code);
      setTargetCompany("");
      await fetchCompanyCodes();
    } catch (err: any) {
      alert(err.message || "Failed to generate company registration code.");
    } finally {
      setGeneratingCode(false);
    }
  };

  const handleApproveCode = async (codeId: number) => {
    try {
      await api.approveCompanyCode(codeId);
      await fetchCompanyCodes();
    } catch (err: any) {
      alert(err.message || "Approval failed.");
    }
  };

  const handleRejectCode = async (codeId: number) => {
    const reason = prompt("Enter rejection reason for company (optional):");
    try {
      await api.rejectCompanyCode(codeId, reason || undefined);
      await fetchCompanyCodes();
    } catch (err: any) {
      alert(err.message || "Rejection failed.");
    }
  };

  const handleAdminLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>, instId: number) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    const file = files[0];
    
    setUploadingLogoId(instId);
    try {
      await api.uploadInstituteLogo(file, instId);
      await fetchData();
    } catch (err: any) {
      alert(err.message || "Failed to upload campus logo.");
    } finally {
      setUploadingLogoId(null);
    }
  };

  useEffect(() => {
    if (token) {
      fetchData();
    }
  }, [token]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        name,
        domain,
        address,
        admin_email: adminEmail,
        admin_password: adminPassword,
        admin_name: adminName,
        admin_phone: adminPhone
      };
      await api.createInstitute(payload);
      
      // Clean forms
      setName("");
      setDomain("");
      setAddress("");
      setAdminEmail("");
      setAdminPassword("");
      setAdminName("");
      setAdminPhone("");
      setCreating(false);
      
      fetchData();
    } catch (err: any) {
      alert(err.message || "Failed to register institute.");
    }
  };

  if (loading && institutes.length === 0) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">Super Admin Control Center</h1>
          <p className="text-slate-400 text-sm mt-1">Manage educational tenancies, generate AI recruiter registration codes, and review approval requests.</p>
        </div>
        {activeTab === "institutes" && (
          !creating ? (
            <button
              onClick={() => setCreating(true)}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-all cursor-pointer"
            >
              🏫 Add Institute
            </button>
          ) : (
            <button
              onClick={() => setCreating(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-all cursor-pointer"
            >
              View Active Tenancies
            </button>
          )
        )}
      </div>

      {/* Main Tab Navigation */}
      <div className="flex bg-slate-900 p-1.5 rounded-xl border border-slate-800 w-fit text-xs font-bold gap-2">
        <button
          onClick={() => setActiveTab("institutes")}
          className={`px-5 py-2.5 rounded-lg transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "institutes"
              ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-md"
              : "text-slate-400 hover:text-white"
          }`}
        >
          🏫 Campus Tenancies
        </button>
        <button
          onClick={() => {
            setActiveTab("companies");
            fetchAdminCompanies();
          }}
          className={`px-5 py-2.5 rounded-lg transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "companies"
              ? "bg-gradient-to-r from-cyan-600 to-teal-600 text-white shadow-md"
              : "text-slate-400 hover:text-white"
          }`}
        >
          🏢 Company Verification
        </button>
        <button
          onClick={() => setActiveTab("company_codes")}
          className={`px-5 py-2.5 rounded-lg transition-all cursor-pointer flex items-center gap-2 relative ${
            activeTab === "company_codes"
              ? "bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md"
              : "text-slate-400 hover:text-white"
          }`}
        >
          🔑 Company Registration Codes & Approvals
          {pendingCodeCount > 0 && (
            <span className="bg-amber-500 text-slate-950 font-extrabold text-[10px] px-2 py-0.5 rounded-full animate-pulse">
              {pendingCodeCount} PENDING
            </span>
          )}
        </button>
        <button
          onClick={() => {
            setActiveTab("student_search");
            if (!hasSearched) handleSearchStudents();
          }}
          className={`px-5 py-2.5 rounded-lg transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "student_search"
              ? "bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-md"
              : "text-slate-400 hover:text-white"
          }`}
        >
          🔍 Search Student Across Colleges
        </button>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Campus Tenancies</span>
          <p className="text-2xl font-extrabold text-white mt-2">{analytics?.total_institutes || institutes.length}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Total Platform Students</span>
          <p className="text-2xl font-extrabold text-emerald-400 mt-2">{analytics?.total_students || 0}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Company Registration Codes</span>
          <p className="text-2xl font-extrabold text-blue-400 mt-2">{companyCodes.length}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Pending Approvals</span>
          <p className={`text-2xl font-extrabold mt-2 ${pendingCodeCount > 0 ? "text-amber-400 animate-pulse" : "text-slate-400"}`}>
            {pendingCodeCount}
          </p>
        </div>
      </div>

      {/* TAB 3: GLOBAL STUDENT & CAMPUS LOOKUP */}
      {activeTab === "student_search" && (
        <div className="space-y-8">
          {/* Global Search Bar Card */}
          <div className="bg-slate-900 border border-purple-500/30 rounded-2xl p-6 shadow-xl relative overflow-hidden">
            <div className="absolute -top-12 -right-12 w-48 h-48 bg-purple-500/10 rounded-full blur-2xl pointer-events-none" />
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  🔍 Global Cross-College Student Lookup
                  <span className="text-xs bg-purple-500/20 text-purple-300 px-2.5 py-0.5 rounded-full border border-purple-500/30 font-mono font-bold">
                    All Registered Institutes
                  </span>
                </h2>
                <p className="text-slate-400 text-xs mt-1">
                  Search any student across all registered colleges by Name, Enrollment No, Roll No, Email, or College Name.
                </p>
              </div>
            </div>

            <form onSubmit={handleSearchStudents} className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
              <div className="md:col-span-2">
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                  Search Query (Student Name / Enrollment / Roll / Email / College Name)
                </label>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="e.g. Aarav Patel, EN101, svit.edu, or Silicon Valley Institute"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-500 transition-all placeholder-slate-600"
                />
              </div>

              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                  Filter by Specific College
                </label>
                <select
                  value={selectedInstituteFilter}
                  onChange={(e) => setSelectedInstituteFilter(e.target.value ? Number(e.target.value) : "")}
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-purple-500 transition-all cursor-pointer"
                >
                  <option value="">All Colleges / Campuses</option>
                  {institutes.map((inst) => (
                    <option key={inst.id} value={inst.id}>
                      {inst.name} ({inst.code || `INST-${String(inst.id).padStart(3, '0')}`})
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-3 flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setSearchQuery("");
                    setSelectedInstituteFilter("");
                    handleSearchStudents(undefined, "", "");
                  }}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-xl transition-all cursor-pointer"
                >
                  Reset Filters
                </button>
                <button
                  type="submit"
                  disabled={searchingStudents}
                  className="px-6 py-2 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 text-white font-bold rounded-xl text-xs shadow-lg transition-all disabled:opacity-50 cursor-pointer flex items-center gap-2"
                >
                  {searchingStudents ? "Searching Across System..." : "🔍 Search Students"}
                </button>
              </div>
            </form>
          </div>

          {/* Search Results Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
            <div className="flex justify-between items-center mb-5">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  Search Results
                  <span className="text-xs bg-slate-800 text-purple-400 font-mono px-2.5 py-0.5 rounded-full font-bold">
                    {totalSearchResults} Found
                  </span>
                </h3>
                <p className="text-slate-400 text-xs mt-0.5">Identified student records and their associated college tenancies.</p>
              </div>
            </div>

            {searchingStudents ? (
              <div className="text-center py-12 text-purple-400 text-sm font-semibold animate-pulse">
                🔍 Searching across all registered colleges and campuses...
              </div>
            ) : searchResults.length === 0 ? (
              <div className="text-center py-12 text-slate-500 text-sm">
                No matching student records found.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 uppercase font-bold tracking-wider">
                      <th className="py-3 px-4">Student Candidate</th>
                      <th className="py-3 px-4">Enrollment / Roll No</th>
                      <th className="py-3 px-4">🏫 Enrolled College & Code</th>
                      <th className="py-3 px-4">Branch / Passing Year</th>
                      <th className="py-3 px-4">CGPA</th>
                      <th className="py-3 px-4">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {searchResults.map((s) => (
                      <tr key={s.student_id} className="hover:bg-slate-800/40 transition-all">
                        <td className="py-3.5 px-4">
                          <div className="font-bold text-white text-sm">{s.full_name}</div>
                          <div className="text-slate-400 text-[11px] font-mono">{s.email}</div>
                        </td>
                        <td className="py-3.5 px-4 font-mono">
                          <div className="text-emerald-400 font-bold">{s.enrollment_number}</div>
                          {s.roll_number && <div className="text-slate-400 text-[11px]">Roll: {s.roll_number}</div>}
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="flex items-center gap-2">
                            <span className="text-base">🏫</span>
                            <div>
                              <div className="text-purple-300 font-extrabold">{s.institute_name}</div>
                              <div className="text-slate-400 text-[11px] font-mono">Code: {s.institute_code}</div>
                            </div>
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-slate-300">
                          <div>{s.branch || "General"}</div>
                          <div className="text-slate-500 text-[11px]">Passout: {s.passing_year}</div>
                        </td>
                        <td className="py-3.5 px-4 text-slate-200 font-bold font-mono">
                          {s.current_cgpa !== null && s.current_cgpa !== undefined ? s.current_cgpa.toFixed(2) : "—"}
                        </td>
                        <td className="py-3.5 px-4">
                          {s.profile_status === "approved" ? (
                            <span className="px-2.5 py-1 bg-emerald-600 text-white rounded-full text-[10px] font-bold">
                              APPROVED ✓
                            </span>
                          ) : s.profile_status === "pending" ? (
                            <span className="px-2.5 py-1 bg-amber-500/20 text-amber-300 border border-amber-500/40 rounded-full text-[10px] font-bold">
                              PENDING REVIEW
                            </span>
                          ) : (
                            <span className="px-2.5 py-1 bg-slate-800 text-slate-300 rounded-full text-[10px]">
                              {s.profile_status || "Registered"}
                            </span>
                          )}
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

      {/* TAB 2: COMPANY REGISTRATION CODES & APPROVALS */}
      {activeTab === "company_codes" && (
        <div className="space-y-8">
          {/* Gemini AI Code Generator Form */}
          <div className="bg-slate-900 border border-blue-500/30 rounded-2xl p-6 shadow-xl relative overflow-hidden">
            <div className="absolute -top-12 -right-12 w-48 h-48 bg-blue-500/10 rounded-full blur-2xl pointer-events-none" />
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  ✨ Generate One-Time Company Registration Code
                  <span className="text-xs bg-blue-500/20 text-blue-300 px-2.5 py-0.5 rounded-full border border-blue-500/30 font-mono">
                    Gemini AI Powered
                  </span>
                </h2>
                <p className="text-slate-400 text-xs mt-1">
                  Generate a branded, single-use code for an enterprise company or recruiter to register on TalentMatrix.
                </p>
              </div>
            </div>

            <form onSubmit={handleGenerateCode} className="flex flex-col sm:flex-row gap-4 items-end">
              <div className="flex-1">
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                  Target Company / Partner Name (Optional)
                </label>
                <input
                  type="text"
                  value={targetCompany}
                  onChange={(e) => setTargetCompany(e.target.value)}
                  placeholder="e.g. Google, Microsoft, TechCorp Ltd."
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600"
                />
              </div>
              <button
                type="submit"
                disabled={generatingCode}
                className="px-6 py-2.5 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-bold rounded-xl text-xs shadow-lg transition-all disabled:opacity-50 cursor-pointer flex items-center gap-2 shrink-0"
              >
                {generatingCode ? "Generating via Gemini..." : "✨ Generate Code"}
              </button>
            </form>

            {latestGenCode && (
              <div className="mt-5 p-4 bg-blue-500/10 border border-blue-500/40 rounded-xl flex items-center justify-between">
                <div>
                  <span className="text-xs text-blue-300 font-semibold uppercase">Generated One-Time Code:</span>
                  <div className="text-xl font-mono font-extrabold text-blue-400 tracking-wider mt-0.5">
                    {latestGenCode}
                  </div>
                </div>
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(latestGenCode);
                    alert(`Copied '${latestGenCode}' to clipboard!`);
                  }}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-lg transition-all cursor-pointer"
                >
                  📋 Copy Code
                </button>
              </div>
            )}
          </div>

          {/* Registration Codes Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
            <div className="flex justify-between items-center mb-5">
              <div>
                <h3 className="text-base font-bold text-white">Generated Registration Codes & Approvals</h3>
                <p className="text-slate-400 text-xs mt-0.5">Review code usage notifications and accept or reject company registrations.</p>
              </div>
              {pendingCodeCount > 0 && (
                <div className="bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs px-3 py-1.5 rounded-xl font-bold flex items-center gap-2">
                  <span className="w-2 h-2 bg-amber-400 rounded-full animate-ping" />
                  {pendingCodeCount} Company Registrations Awaiting Super Admin Review
                </div>
              )}
            </div>

            {companyCodes.length === 0 ? (
              <div className="text-center py-12 text-slate-500 text-sm">
                No company registration codes generated yet. Click "Generate Code" above to create one.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 uppercase font-bold tracking-wider">
                      <th className="py-3 px-4">Code</th>
                      <th className="py-3 px-4">Intended Company</th>
                      <th className="py-3 px-4">Status</th>
                      <th className="py-3 px-4">Used By (Company / Email)</th>
                      <th className="py-3 px-4">Used At</th>
                      <th className="py-3 px-4 text-right">Actions / Review</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {companyCodes.map((c) => (
                      <tr key={c.id} className={`hover:bg-slate-800/40 transition-all ${c.status === 'used' ? 'bg-amber-500/5' : ''}`}>
                        <td className="py-3.5 px-4 font-mono font-extrabold text-blue-400 tracking-wider">
                          {c.code}
                        </td>
                        <td className="py-3.5 px-4 text-slate-300 font-semibold">
                          {c.target_company_name || <span className="text-slate-600 font-normal">General</span>}
                        </td>
                        <td className="py-3.5 px-4">
                          {c.status === "active" && (
                            <span className="px-2.5 py-1 bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 rounded-full text-[10px] font-bold">
                              ACTIVE (UNUSED)
                            </span>
                          )}
                          {c.status === "used" && (
                            <span className="px-2.5 py-1 bg-amber-500/20 text-amber-300 border border-amber-500/40 rounded-full text-[10px] font-extrabold animate-pulse">
                              🔔 PENDING APPROVAL
                            </span>
                          )}
                          {c.status === "approved" && (
                            <span className="px-2.5 py-1 bg-emerald-600 text-white rounded-full text-[10px] font-bold">
                              APPROVED ✓
                            </span>
                          )}
                          {c.status === "rejected" && (
                            <span className="px-2.5 py-1 bg-rose-500/20 text-rose-300 border border-rose-500/40 rounded-full text-[10px] font-bold">
                              REJECTED ✕
                            </span>
                          )}
                        </td>
                        <td className="py-3.5 px-4">
                          {c.used_by_company_name ? (
                            <div>
                              <div className="text-white font-bold">{c.used_by_company_name}</div>
                              <div className="text-slate-400 text-[11px] font-mono">{c.used_by_user_email}</div>
                            </div>
                          ) : (
                            <span className="text-slate-600">—</span>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-slate-400">
                          {c.used_at ? new Date(c.used_at).toLocaleDateString() : "Not used yet"}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          {c.status === "used" ? (
                            <div className="flex gap-2 justify-end">
                              <button
                                onClick={() => handleApproveCode(c.id)}
                                className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-lg transition-all shadow cursor-pointer"
                              >
                                ✓ Accept
                              </button>
                              <button
                                onClick={() => handleRejectCode(c.id)}
                                className="px-3 py-1.5 bg-rose-600 hover:bg-rose-500 text-white font-bold text-xs rounded-lg transition-all shadow cursor-pointer"
                              >
                                ✕ Reject
                              </button>
                            </div>
                          ) : c.status === "approved" ? (
                            <span className="text-emerald-400 text-xs font-bold">Verified & Active</span>
                          ) : c.status === "rejected" ? (
                            <span className="text-rose-400 text-xs">Access Revoked</span>
                          ) : (
                            <button
                              onClick={() => {
                                navigator.clipboard.writeText(c.code);
                                alert(`Copied '${c.code}' to clipboard!`);
                              }}
                              className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-semibold rounded transition-all cursor-pointer"
                            >
                              Copy Code
                            </button>
                          )}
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

      {/* TAB: COMPANY VERIFICATION & GOVERNANCE */}
      {activeTab === "companies" && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex flex-wrap justify-between items-center gap-4">
            <div>
              <h2 className="text-lg font-bold text-white">Company Verification & Governance</h2>
              <p className="text-xs text-slate-400">Review verification documents and manage company lifecycle: Pending, Under Review, Verified, Rejected, Suspended.</p>
            </div>
            <select
              value={companyFilter}
              onChange={(e) => {
                setCompanyFilter(e.target.value);
                fetchAdminCompanies(e.target.value);
              }}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white"
            >
              <option value="">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="under_review">Under Review</option>
              <option value="verified">Verified</option>
              <option value="rejected">Rejected</option>
              <option value="suspended">Suspended</option>
            </select>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 uppercase font-bold">
                  <th className="py-3 px-3">Company</th>
                  <th className="py-3 px-3">Contact</th>
                  <th className="py-3 px-3">Docs / Team / Jobs</th>
                  <th className="py-3 px-3">Verification</th>
                  <th className="py-3 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {adminCompanies.map((comp) => (
                  <tr key={comp.id} className="hover:bg-slate-800/30">
                    <td className="py-3 px-3">
                      <div className="font-bold text-white">{comp.name}</div>
                      <div className="text-slate-400">{comp.industry || "General"} • {comp.headquarters_city || "India"}</div>
                    </td>
                    <td className="py-3 px-3 text-slate-300">
                      <div>{comp.contact_email || comp.primary_recruiter_email || "—"}</div>
                      <div className="text-slate-500">{comp.contact_phone || ""}</div>
                    </td>
                    <td className="py-3 px-3 text-slate-300">
                      {comp.documents_count} docs • {comp.team_count} recruiters • {comp.jobs_count} jobs
                    </td>
                    <td className="py-3 px-3">
                      <span className="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase bg-slate-800 text-emerald-300 border border-slate-700">
                        {comp.verification_status}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right whitespace-nowrap space-x-1.5">
                      <button onClick={() => handleUpdateCompanyVerification(comp.id, "under_review")} className="px-2.5 py-1 rounded bg-cyan-600/20 text-cyan-300 border border-cyan-500/30 hover:bg-cyan-600/40 cursor-pointer">Review</button>
                      <button onClick={() => handleUpdateCompanyVerification(comp.id, "verified")} className="px-2.5 py-1 rounded bg-emerald-600/20 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-600/40 cursor-pointer">Verify</button>
                      <button onClick={() => handleUpdateCompanyVerification(comp.id, "rejected")} className="px-2.5 py-1 rounded bg-rose-600/20 text-rose-300 border border-rose-500/30 hover:bg-rose-600/40 cursor-pointer">Reject</button>
                      <button onClick={() => handleUpdateCompanyVerification(comp.id, "suspended")} className="px-2.5 py-1 rounded bg-red-900/30 text-red-300 border border-red-500/30 hover:bg-red-900/50 cursor-pointer">Suspend</button>
                    </td>
                  </tr>
                ))}
                {adminCompanies.length === 0 && (
                  <tr><td colSpan={5} className="text-center py-8 text-slate-500">No companies match this filter.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 1: CAMPUS TENANCIES */}
      {activeTab === "institutes" && (!creating ? (
        /* Tenancies Table & Live Weak Skill Clusters Grid */
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md overflow-x-auto">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Active Campus Tenancies</h2>
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-500 uppercase font-bold tracking-wider">
                  <th className="py-3 px-4">Logo</th>
                  <th className="py-3 px-4">Campus Name</th>
                  <th className="py-3 px-4">Code / Join</th>
                  <th className="py-3 px-4">Domain</th>
                  <th className="py-3 px-4">Subscription</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {institutes.map((inst) => (
                  <tr key={inst.id} className="hover:bg-slate-950/40 text-slate-300 font-medium">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className="h-10 w-10 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center overflow-hidden shrink-0">
                          {inst.logo_url ? (
                            <img src={getImageUrl(inst.logo_url)} alt={inst.name} className="w-full h-full object-contain p-0.5" />
                          ) : (
                            <span className="text-sm">🏫</span>
                          )}
                        </div>
                        <label className="text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 px-2 py-1 rounded cursor-pointer transition-all">
                          {uploadingLogoId === inst.id ? "..." : "Logo"}
                          <input type="file" accept="image/*" onChange={(e) => handleAdminLogoUpload(e, inst.id)} className="hidden" />
                        </label>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-white font-bold">
                      <div>{inst.name}</div>
                      {inst.admin_name && (
                        <div className="text-[11px] text-slate-400 font-normal flex items-center gap-1.5 flex-wrap mt-0.5">
                          <span>👤 {inst.admin_name}</span>
                          <span>•</span>
                          <span className="font-mono text-slate-300">📧 {inst.admin_email}</span>
                          {inst.admin_phone && (
                            <>
                              <span>•</span>
                              <span className="font-mono text-emerald-400 font-bold">📱 {inst.admin_phone}</span>
                            </>
                          )}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-emerald-400">{inst.code || `INST-${String(inst.id).padStart(3, '0')}`}</td>
                    <td className="py-3 px-4 font-mono">{inst.domain}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="bg-emerald-500/10 text-emerald-400 text-[10px] uppercase font-bold px-2 py-1 rounded border border-emerald-500/20 whitespace-nowrap inline-block">
                        {inst.subscription_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <button
                        onClick={() => handleOpenEditInstituteModal(inst)}
                        className="px-3 py-1.5 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 border border-purple-500/40 text-xs font-bold rounded-lg transition-all cursor-pointer shadow-sm flex items-center gap-1.5 ml-auto"
                      >
                        ✏️ Edit Campus
                      </button>
                    </td>
                  </tr>
                ))}
                {institutes.length === 0 && (
                  <tr>
                    <td colSpan={6} className="text-center py-8 text-slate-500">
                      No institutes found. Click 'Add Institute' to register.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Live Weak Skill Clusters Component */}
          <div>
            <WeakSkillClusters clusters={analytics?.weak_skill_clusters} title="⚠️ Platform Weak Skill Clusters" />
          </div>
        </div>
      ) : (
        /* Register Institute Form */
        <form onSubmit={handleRegister} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-6">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3">Tenancy Setup</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Campus Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Silicon Valley Institute of Technology"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Domain</label>
              <input
                type="text"
                required
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                placeholder="e.g., svit.edu"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-slate-400 text-xs font-semibold mb-2">Address</label>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="e.g., 200 Technology Way, San Jose, CA"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
          </div>

          <h3 className="text-sm font-bold text-white border-t border-slate-800 pt-6 pb-2 uppercase tracking-wider text-slate-400">Primary Administrator Credentials</h3>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Full Name</label>
              <input
                type="text"
                required
                value={adminName}
                onChange={(e) => setAdminName(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Email</label>
              <input
                type="email"
                required
                value={adminEmail}
                onChange={(e) => setAdminEmail(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">📱 Admin Phone Number</label>
              <input
                type="tel"
                value={adminPhone}
                onChange={(e) => setAdminPhone(e.target.value)}
                placeholder="e.g. +91 9876543210"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Password</label>
              <input
                type="password"
                required
                value={adminPassword}
                onChange={(e) => setAdminPassword(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white font-bold rounded-lg text-xs tracking-wider uppercase transition-all cursor-pointer"
          >
            Register Tenancy
          </button>
        </form>
      ))}

      {/* EDIT INSTITUTE MODAL */}
      {editingInstitute && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-bold text-white flex items-center gap-2">
                  <span>🏫 Edit Campus Tenancy Info</span>
                  <span className="text-xs bg-purple-500/20 text-purple-300 px-2.5 py-0.5 rounded-full border border-purple-500/30 font-mono">
                    ID: #{editingInstitute.id}
                  </span>
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Update institution details, join code, domain, location, and primary administrator credentials.
                </p>
              </div>
              <button
                onClick={() => setEditingInstitute(null)}
                className="text-slate-400 hover:text-white font-bold transition-all cursor-pointer text-base"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveInstituteEdit} className="space-y-5 text-xs">
              <h4 className="font-extrabold text-purple-400 uppercase tracking-wider text-[11px] border-b border-slate-800/80 pb-2">
                🏛️ Institution Metadata & Code
              </h4>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block font-bold text-slate-300 mb-1">Campus Name *</label>
                  <input
                    type="text"
                    required
                    value={editInstFormData.name}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, name: e.target.value })}
                    placeholder="e.g. Silicon Valley Institute of Technology"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-emerald-400 mb-1">🏫 Institute Join Code *</label>
                  <input
                    type="text"
                    value={editInstFormData.code}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, code: e.target.value })}
                    placeholder="e.g. SVIT2026"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono font-bold uppercase"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Campus Domain</label>
                  <input
                    type="text"
                    value={editInstFormData.domain}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, domain: e.target.value })}
                    placeholder="e.g. svit.edu"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Website URL</label>
                  <input
                    type="url"
                    value={editInstFormData.website}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, website: e.target.value })}
                    placeholder="https://svit.edu"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500 font-mono"
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="block font-bold text-slate-300 mb-1">Street Address</label>
                  <input
                    type="text"
                    value={editInstFormData.address}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, address: e.target.value })}
                    placeholder="e.g. 200 Technology Way"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">City</label>
                  <input
                    type="text"
                    value={editInstFormData.city}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, city: e.target.value })}
                    placeholder="e.g. San Jose"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">State / Province</label>
                  <input
                    type="text"
                    value={editInstFormData.state}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, state: e.target.value })}
                    placeholder="e.g. California"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Country</label>
                  <input
                    type="text"
                    value={editInstFormData.country}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, country: e.target.value })}
                    placeholder="e.g. USA"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Subscription Plan Status</label>
                  <select
                    value={editInstFormData.subscription_status}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, subscription_status: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-purple-500 font-bold"
                  >
                    <option value="active">ACTIVE (Full Platform)</option>
                    <option value="trial">TRIAL (30 Days Evaluation)</option>
                    <option value="suspended">SUSPENDED (Access Paused)</option>
                  </select>
                </div>
              </div>

              <h4 className="font-extrabold text-blue-400 uppercase tracking-wider text-[11px] border-b border-slate-800/80 pb-2 pt-3">
                👤 Primary Administrator Credentials
              </h4>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block font-bold text-slate-300 mb-1">Admin Full Name</label>
                  <input
                    type="text"
                    value={editInstFormData.admin_name}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, admin_name: e.target.value })}
                    placeholder="e.g. Dr. Robert Vance"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Admin Email Address</label>
                  <input
                    type="email"
                    value={editInstFormData.admin_email}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, admin_email: e.target.value })}
                    placeholder="admin@svit.edu"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-blue-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">📱 Admin Phone Number</label>
                  <input
                    type="tel"
                    value={editInstFormData.admin_phone}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, admin_phone: e.target.value })}
                    placeholder="e.g. +91 9876543210"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-blue-500 font-mono"
                  />
                </div>

                <div className="md:col-span-2 bg-slate-950 border border-amber-500/30 p-4 rounded-2xl space-y-2">
                  <label className="block font-bold text-amber-300 text-xs uppercase tracking-wider">
                    🔑 Reset Administrator Password (Optional)
                  </label>
                  <input
                    type="password"
                    value={editInstFormData.admin_password}
                    onChange={(e) => setEditInstFormData({ ...editInstFormData, admin_password: e.target.value })}
                    placeholder="Leave blank to keep existing password (or type new password)"
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-3 text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 font-mono text-xs"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setEditingInstitute(null)}
                  className="px-5 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold hover:bg-slate-700 transition-all cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingInstitute}
                  className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 text-white text-xs font-bold shadow-lg transition-all cursor-pointer disabled:opacity-50"
                >
                  {savingInstitute ? "Saving Campus Info..." : "Save Campus Info 🚀"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
