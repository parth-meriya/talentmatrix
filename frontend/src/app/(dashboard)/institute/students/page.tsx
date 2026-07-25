"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function ManageStudentsPage() {
  const { token } = useAuth();
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);
  const [creating, setCreating] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Search & Advanced Filter State
  const [searchQuery, setSearchQuery] = useState("");
  const [showFilterDrawer, setShowFilterDrawer] = useState(true); // Default open for maximum visibility
  const [selectedCourse, setSelectedCourse] = useState("all");
  const [minCgpaFilter, setMinCgpaFilter] = useState<number>(0);
  const [minSkillsFilter, setMinSkillsFilter] = useState<number>(0);
  const [selectedGradYear, setSelectedGradYear] = useState("all");

  // Single Student Registration Form States
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [password, setPassword] = useState("");
  const [enrollmentNumber, setEnrollmentNumber] = useState("");
  const [rollNumber, setRollNumber] = useState("");
  const [branch, setBranch] = useState("");
  const [division, setDivision] = useState("");
  const [passingYear, setPassingYear] = useState<number | "">(2026);
  const [cgpa, setCgpa] = useState<number>(0.0);

  // Edit Student Modal State
  const [editingStudent, setEditingStudent] = useState<any | null>(null);
  const [showPasswordInput, setShowPasswordInput] = useState(false);
  const [editFormData, setEditFormData] = useState({
    full_name: "",
    email: "",
    phone_number: "",
    enrollment_number: "",
    roll_number: "",
    branch: "",
    division: "",
    passing_year: 2026,
    current_cgpa: 0.0,
    course: "",
    semester: "",
    department_name: "",
    graduation_year: 2026,
    dob: "",
    gender: "",
    city: "",
    linkedin_url: "",
    github_url: "",
    password: ""
  });
  const [savingEdit, setSavingEdit] = useState(false);

  const fetchStudents = async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      const data = await api.getInstituteStudents();
      setStudents(data || []);
    } catch (err: any) {
      console.error(err);
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchStudents();
    }
  }, [token]);

  const handleCreateSingleStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors([]);
    setSuccessMsg(null);

    try {
      const payload = {
        full_name: fullName,
        email,
        phone_number: phoneNumber,
        password,
        enrollment_number: enrollmentNumber,
        roll_number: rollNumber,
        branch: branch,
        division: division,
        passing_year: passingYear ? Number(passingYear) : 2026,
        current_cgpa: cgpa,
        course: branch
      };
      await api.createStudent(payload);
      setSuccessMsg(`Student profile '${fullName}' (${enrollmentNumber}) created successfully!`);
      
      setFullName("");
      setEmail("");
      setPhoneNumber("");
      setPassword("");
      setEnrollmentNumber("");
      setRollNumber("");
      setBranch("");
      setDivision("");
      setPassingYear(2026);
      setCgpa(0.0);
      setCreating(false);

      fetchStudents(false);
    } catch (err: any) {
      setErrors([err.message || "Failed to register student candidate."]);
    }
  };

  const handleOpenEditModal = (student: any) => {
    setEditingStudent(student);
    setEditFormData({
      full_name: student.full_name || "",
      email: student.email || "",
      phone_number: student.phone_number || "",
      enrollment_number: student.enrollment_number || "",
      roll_number: student.roll_number || "",
      branch: student.branch || student.course || "",
      division: student.division || "",
      passing_year: student.passing_year || student.graduation_year || 2026,
      current_cgpa: student.current_cgpa || 0.0,
      course: student.course || student.branch || "",
      semester: student.semester || "",
      department_name: student.department || student.course || student.branch || "",
      graduation_year: student.passing_year || student.graduation_year || 2026,
      dob: student.dob || "",
      gender: student.gender || "",
      city: student.city || "",
      linkedin_url: student.linkedin_url || "",
      github_url: student.github_url || "",
      password: ""
    });
  };

  const handleSaveEditStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingStudent) return;

    const studentToEdit = editingStudent;
    const updatedData = { ...editFormData };

    // Close modal instantly (<5ms response time)
    setEditingStudent(null);
    setErrors([]);
    setSuccessMsg(`Student candidate '${updatedData.full_name}' updated successfully!`);

    // Instant Optimistic UI state update
    setStudents((prev) =>
      prev.map((s) =>
        s.id === studentToEdit.id
          ? {
              ...s,
              full_name: updatedData.full_name,
              enrollment_number: updatedData.enrollment_number,
              roll_number: updatedData.roll_number,
              branch: updatedData.branch || updatedData.course,
              division: updatedData.division,
              passing_year: updatedData.passing_year,
              current_cgpa: updatedData.current_cgpa,
              course: updatedData.course || updatedData.branch
            }
          : s
      )
    );

    // Silent background sync
    try {
      await api.updateInstituteStudentProfile(studentToEdit.id, updatedData);
      fetchStudents(false);
    } catch (err: any) {
      setErrors([err.message || "Failed to update student profile."]);
      fetchStudents(false);
    }
  };

  const handleCSVUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    const file = files[0];
    const formData = new FormData();
    formData.append("file", file);

    setImporting(true);
    setErrors([]);
    setSuccessMsg(null);

    try {
      const res = await api.importStudentsCSV(formData);
      if (res.errors && res.errors.length > 0) {
        setErrors(res.errors);
      }
      setSuccessMsg(`Successfully registered ${res.imported_count} new student profiles.`);
      fetchStudents(false);
    } catch (err: any) {
      setErrors([err.message || "Failed to process student CSV."]);
    } finally {
      setImporting(false);
    }
  };

  const handleDownload = async (format: string) => {
    try {
      const blob = await api.downloadStudentReport(format);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `Student_Roster_${new Date().toISOString().split("T")[0]}.${format === "excel" ? "xlsx" : "csv"}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err: any) {
      alert("Failed to compile report download.");
    }
  };

  // Derive unique courses for the filter dropdown
  const availableCourses = Array.from(
    new Set(students.map((s) => s.course || s.department).filter(Boolean))
  );

  // Calculate active filters count
  const activeFiltersCount =
    (selectedCourse !== "all" ? 1 : 0) +
    (minCgpaFilter > 0 ? 1 : 0) +
    (minSkillsFilter > 0 ? 1 : 0) +
    (selectedGradYear !== "all" ? 1 : 0);

  const resetAllFilters = () => {
    setSelectedCourse("all");
    setMinCgpaFilter(0);
    setMinSkillsFilter(0);
    setSelectedGradYear("all");
    setSearchQuery("");
  };

  // Filter students based on search query and advanced criteria
  const filteredStudents = students.filter((st) => {
    // 1. Search Query Filter
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const name = (st.full_name || "").toLowerCase();
      const enroll = (st.enrollment_number || "").toLowerCase();
      const roll = (st.roll_number || "").toLowerCase();
      const branch = (st.branch || "").toLowerCase();
      const div = (st.division || "").toLowerCase();
      const passYear = (st.passing_year || st.graduation_year || "").toString();
      const course = (st.course || "").toLowerCase();
      const dept = (st.department || "").toLowerCase();
      const matchesSearch = name.includes(q) || enroll.includes(q) || roll.includes(q) || branch.includes(q) || div.includes(q) || passYear.includes(q) || course.includes(q) || dept.includes(q);
      if (!matchesSearch) return false;
    }

    // 2. Course Filter
    if (selectedCourse !== "all") {
      const stCourse = st.course || st.department || "";
      if (stCourse !== selectedCourse) return false;
    }

    // 3. Minimum CGPA Filter
    if (minCgpaFilter > 0) {
      if ((st.current_cgpa || 0) < minCgpaFilter) return false;
    }

    // 4. Minimum Skills Filter
    if (minSkillsFilter > 0) {
      if ((st.skills?.length || 0) < minSkillsFilter) return false;
    }

    // 5. Graduation Year Filter
    if (selectedGradYear !== "all") {
      if (String(st.graduation_year) !== selectedGradYear) return false;
    }

    return true;
  });

  if (loading && students.length === 0) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Header Bar */}
      <div className="flex justify-between items-center flex-wrap gap-4 bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white">🎓 Student Candidate Management</h1>
          <p className="text-slate-400 text-xs mt-1">Search & filter enrolled students, edit candidate profiles, add single students, or import CSV rosters.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          {!creating ? (
            <button
              onClick={() => setCreating(true)}
              className="px-4 py-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold rounded-2xl shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
            >
              ➕ Add Single Student
            </button>
          ) : (
            <button
              onClick={() => setCreating(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-2xl transition-all cursor-pointer"
            >
              View Roster Table
            </button>
          )}

          <button
            onClick={() => handleDownload("csv")}
            className="px-3.5 py-2 bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs font-semibold rounded-2xl transition-all cursor-pointer"
          >
            📥 Export CSV
          </button>
          <button
            onClick={() => handleDownload("excel")}
            className="px-3.5 py-2 bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs font-semibold rounded-2xl transition-all cursor-pointer"
          >
            📥 Export Excel
          </button>
        </div>
      </div>

      {successMsg && (
        <div className="bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 p-4 rounded-2xl text-xs flex items-center justify-between">
          <p className="font-medium">{successMsg}</p>
          <button onClick={() => setSuccessMsg(null)} className="text-xs font-bold">✕</button>
        </div>
      )}

      {errors.length > 0 && (
        <div className="bg-red-950/50 border border-red-500/40 text-red-300 p-5 rounded-3xl text-xs space-y-3 shadow-2xl relative">
          <div className="flex items-center justify-between border-b border-red-500/20 pb-2">
            <div className="flex items-center gap-2">
              <span className="text-base">⚠️</span>
              <strong className="font-bold text-red-200 text-sm">
                CSV Import Issues ({errors.length} {errors.length === 1 ? "Notice" : "Notices"})
              </strong>
            </div>
            <button
              onClick={() => setErrors([])}
              className="px-3.5 py-1.5 bg-red-900/80 hover:bg-red-800 text-red-100 rounded-xl text-xs font-bold transition-all border border-red-500/40 cursor-pointer flex items-center gap-1.5 shadow-md"
              title="Cancel / Dismiss Issues"
            >
              <span>✕</span>
              <span>Cancel / Dismiss</span>
            </button>
          </div>

          <div className="max-h-60 overflow-y-auto pr-2 space-y-1 text-slate-300 font-mono text-[11px]">
            {errors.map((err, i) => (
              <p key={i} className="py-1 border-b border-red-900/30 last:border-0 flex items-start gap-2">
                <span className="text-red-400 font-bold">•</span>
                <span>{err}</span>
              </p>
            ))}
          </div>

          <div className="flex justify-between items-center pt-2 border-t border-red-500/20 text-[11px]">
            <span className="text-slate-400">Fix CSV file headers or duplicate candidate records and re-upload.</span>
            <button
              onClick={() => setErrors([])}
              className="text-red-300 hover:text-white font-bold underline cursor-pointer"
            >
              Close & Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Register Single Student Panel */}
      {creating && (
        <form onSubmit={handleCreateSingleStudent} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 shadow-2xl space-y-6">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3">👤 Register New Student Candidate</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Student Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Alex Johnson"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Enrollment Number</label>
              <input
                type="text"
                required
                value={enrollmentNumber}
                onChange={(e) => setEnrollmentNumber(e.target.value)}
                placeholder="e.g. EN2026_101"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Account Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="e.g. alex.johnson@technology.edu"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">📱 Mobile / Phone Number</label>
              <input
                type="tel"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="e.g. +91 9876543210"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Initial Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Assign account password"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Current CGPA (Optional)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="10"
                value={cgpa}
                onChange={(e) => setCgpa(parseFloat(e.target.value) || 0)}
                placeholder="e.g. 8.75"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500 font-mono"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold rounded-2xl text-xs tracking-wider uppercase transition-all shadow-lg shadow-emerald-950/40 cursor-pointer"
          >
            Register Student Profile 🚀
          </button>
        </form>
      )}

      {/* Main Roster Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* CSV Bulk Importer Sidebar */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl h-fit">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">📂 CSV Roster Import</h2>
          <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-800 hover:border-emerald-500/50 rounded-2xl p-6 cursor-pointer bg-slate-950 transition-all text-center group">
            <span className="text-3xl mb-2">📁</span>
            <span className="text-xs text-slate-300 font-semibold group-hover:text-emerald-400">
              {importing ? "Processing CSV..." : "Upload Student CSV"}
            </span>
            <span className="text-[10px] text-slate-500 mt-1 block">
              Columns: email, password, enrollment_number, full_name, cgpa
            </span>
            <input
              type="file"
              accept=".csv"
              disabled={importing}
              onChange={handleCSVUpload}
              className="hidden"
            />
          </label>
        </div>

        {/* Roster Datatable */}
        <div className="lg:col-span-3 bg-slate-900/60 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl p-6 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              Enrolled Students ({filteredStudents.length} of {students.length})
            </h2>

            <div className="flex items-center gap-3 w-full md:w-auto">
              {/* Dynamic Search Bar (Search by Name, ENO, or Course/College) */}
              <div className="relative flex-1 md:w-64">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="🔍 Search name, ENO, course..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery("")}
                    className="absolute right-3 top-2.5 text-xs text-slate-500 hover:text-white"
                  >
                    ✕
                  </button>
                )}
              </div>

              {/* Filter Toggle Button */}
              <button
                type="button"
                onClick={() => setShowFilterDrawer(!showFilterDrawer)}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition-all cursor-pointer ${
                  showFilterDrawer || activeFiltersCount > 0
                    ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/50 shadow-md shadow-emerald-950/40"
                    : "bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700"
                }`}
              >
                <span>🔍 Filter Controls</span>
                {activeFiltersCount > 0 && (
                  <span className="bg-emerald-500 text-slate-950 text-[10px] font-black w-5 h-5 rounded-full flex items-center justify-center">
                    {activeFiltersCount}
                  </span>
                )}
              </button>
            </div>
          </div>

          {/* Prominent Candidate Filter Controls Drawer */}
          {showFilterDrawer && (
            <div className="bg-slate-950/90 border border-emerald-500/30 rounded-2xl p-5 space-y-4 shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-2">
                  🎯 Candidate Filters & Criteria
                </h3>
                {activeFiltersCount > 0 && (
                  <button
                    onClick={resetAllFilters}
                    className="text-[11px] text-amber-400 hover:text-amber-300 font-bold transition-all cursor-pointer"
                  >
                    🔄 Reset All Filters
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 text-xs">
                {/* Course Filter */}
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Course / Department</label>
                  <select
                    value={selectedCourse}
                    onChange={(e) => setSelectedCourse(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-emerald-500"
                  >
                    <option value="all">All Courses / Departments</option>
                    {availableCourses.map((c: any, idx) => (
                      <option key={idx} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Min CGPA Filter */}
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Minimum CGPA Cutoff</label>
                  <select
                    value={minCgpaFilter}
                    onChange={(e) => setMinCgpaFilter(parseFloat(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-emerald-500 font-mono"
                  >
                    <option value={0}>All CGPA Scores</option>
                    <option value={6.0}>6.0+ CGPA</option>
                    <option value={7.0}>7.0+ CGPA</option>
                    <option value={7.5}>7.5+ CGPA</option>
                    <option value={8.0}>8.0+ CGPA</option>
                    <option value={8.5}>8.5+ CGPA</option>
                    <option value={9.0}>9.0+ CGPA</option>
                  </select>
                </div>

                {/* Min Skills Filter */}
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Verified Skills</label>
                  <select
                    value={minSkillsFilter}
                    onChange={(e) => setMinSkillsFilter(parseInt(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-emerald-500"
                  >
                    <option value={0}>All Candidates</option>
                    <option value={1}>1+ Verified Skills</option>
                    <option value={3}>3+ Verified Skills</option>
                    <option value={5}>5+ Verified Skills</option>
                  </select>
                </div>

                {/* Graduation Year */}
                <div>
                  <label className="block text-slate-400 font-semibold mb-1">Passing Batch Year</label>
                  <select
                    value={selectedGradYear}
                    onChange={(e) => setSelectedGradYear(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-emerald-500 font-mono"
                  >
                    <option value="all">All Passing Years</option>
                    <option value="2024">Class of 2024</option>
                    <option value="2025">Class of 2025</option>
                    <option value="2026">Class of 2026</option>
                    <option value="2027">Class of 2027</option>
                  </select>
                </div>
              </div>
            </div>
          )}
          
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold tracking-wider border-b border-slate-800">
                  <th className="py-4 px-4">Name</th>
                  <th className="py-4 px-4">Enrollment Number</th>
                  <th className="py-4 px-4">Roll No</th>
                  <th className="py-4 px-4">Branch / Div</th>
                  <th className="py-4 px-4">Passing Year</th>
                  <th className="py-4 px-4">CGPA</th>
                  <th className="py-4 px-4">Skills</th>
                  <th className="py-4 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredStudents.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-800/30 text-slate-300 font-medium transition-all">
                    <td className="py-4 px-4">
                      <div className="font-bold text-white">{st.full_name}</div>
                      <div className="text-[10px] text-slate-400">{st.course || st.department || "Computer Science"}</div>
                    </td>
                    <td className="py-4 px-4 font-mono text-slate-400">{st.enrollment_number}</td>
                    <td className="py-4 px-4 font-mono text-purple-400 font-bold">{st.roll_number || "N/A"}</td>
                    <td className="py-4 px-4">
                      <span className="text-white font-bold">{st.branch || st.course || "N/A"}</span>
                      {st.division && <span className="text-[10px] bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded ml-1 font-mono">Div {st.division}</span>}
                    </td>
                    <td className="py-4 px-4 font-mono text-amber-400 font-bold">{st.passing_year || st.graduation_year || "N/A"}</td>
                    <td className="py-4 px-4 text-emerald-400 font-bold font-mono">{st.current_cgpa ? st.current_cgpa.toFixed(2) : "0.00"}</td>
                    <td className="py-4 px-4 whitespace-nowrap">
                      <span className="bg-purple-500/10 text-purple-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-purple-500/30 whitespace-nowrap inline-block">
                        {st.skills?.length || 0} Verified {st.skills?.length === 1 ? "Skill" : "Skills"}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => handleOpenEditModal(st)}
                        className="px-3 py-1.5 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-bold transition-all cursor-pointer"
                      >
                        ✏️ Edit Student
                      </button>
                    </td>
                  </tr>
                ))}
                {filteredStudents.length === 0 && (
                  <tr>
                    <td colSpan={8} className="text-center py-12 text-slate-500">
                      No matching student records found for the applied search & filter criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Edit Student Modal */}
      {editingStudent && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-bold text-white">✏️ Edit Student Profile</h3>
                <p className="text-xs text-slate-400">{editingStudent.full_name} ({editingStudent.enrollment_number})</p>
              </div>
              <button onClick={() => setEditingStudent(null)} className="text-slate-400 hover:text-white font-bold">✕</button>
            </div>

            <form onSubmit={handleSaveEditStudent} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block font-bold text-slate-300 mb-1">Full Name *</label>
                  <input
                    type="text"
                    required
                    value={editFormData.full_name}
                    onChange={(e) => setEditFormData({ ...editFormData, full_name: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Account Email *</label>
                  <input
                    type="email"
                    required
                    value={editFormData.email}
                    onChange={(e) => setEditFormData({ ...editFormData, email: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">📱 Mobile / Phone Number</label>
                  <input
                    type="tel"
                    value={editFormData.phone_number}
                    onChange={(e) => setEditFormData({ ...editFormData, phone_number: e.target.value })}
                    placeholder="e.g. +91 9876543210"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Enrollment Number *</label>
                  <input
                    type="text"
                    required
                    value={editFormData.enrollment_number}
                    onChange={(e) => setEditFormData({ ...editFormData, enrollment_number: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Roll Number</label>
                  <input
                    type="text"
                    value={editFormData.roll_number}
                    onChange={(e) => setEditFormData({ ...editFormData, roll_number: e.target.value })}
                    placeholder="e.g. 21CS045"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Division / Sec</label>
                  <input
                    type="text"
                    value={editFormData.division}
                    onChange={(e) => setEditFormData({ ...editFormData, division: e.target.value })}
                    placeholder="e.g. Div A"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Branch / Course</label>
                  <input
                    type="text"
                    value={editFormData.branch}
                    onChange={(e) => setEditFormData({ ...editFormData, branch: e.target.value, course: e.target.value })}
                    placeholder="e.g. Computer Engineering"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Passing Year</label>
                  <input
                    type="number"
                    value={editFormData.passing_year}
                    onChange={(e) => setEditFormData({ ...editFormData, passing_year: parseInt(e.target.value) || 2026, graduation_year: parseInt(e.target.value) || 2026 })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Current CGPA</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="10"
                    value={editFormData.current_cgpa}
                    onChange={(e) => setEditFormData({ ...editFormData, current_cgpa: parseFloat(e.target.value) || 0 })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
                </div>

                <div className="md:col-span-2 bg-slate-950 border border-amber-500/30 p-4 rounded-2xl space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="block font-bold text-amber-300 text-xs uppercase tracking-wider flex items-center gap-1.5">
                      <span>🔑 Reset Candidate Account Password</span>
                    </label>
                    <span className="text-[10px] bg-amber-500/10 text-amber-300 border border-amber-500/30 px-2 py-0.5 rounded-full font-mono font-bold">
                      Default: StudentPass123!
                    </span>
                  </div>

                  <div className="relative">
                    <input
                      type={showPasswordInput ? "text" : "password"}
                      value={editFormData.password}
                      onChange={(e) => setEditFormData({ ...editFormData, password: e.target.value })}
                      placeholder="Current Password: StudentPass123! (Type new password to update)"
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl p-3 pr-10 text-white placeholder-slate-400 focus:outline-none focus:border-amber-500 font-mono text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPasswordInput(!showPasswordInput)}
                      className="absolute right-3 top-3 text-xs text-slate-400 hover:text-white cursor-pointer"
                      title={showPasswordInput ? "Hide Password" : "Show Password"}
                    >
                      {showPasswordInput ? "🙈" : "👁️"}
                    </button>
                  </div>

                  <p className="text-[10px] text-slate-400">
                    Students cannot change their own passwords. Active password: <strong className="text-amber-300 font-mono font-bold">StudentPass123!</strong> (or previously updated password).
                  </p>
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setEditingStudent(null)}
                  className="px-4 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold hover:bg-slate-700 transition-all cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingEdit}
                  className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
                >
                  {savingEdit ? "Saving Changes..." : "Save Student Profile 🚀"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
