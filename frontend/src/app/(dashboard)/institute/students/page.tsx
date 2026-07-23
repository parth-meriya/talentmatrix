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

  // Search & Filter State
  const [searchQuery, setSearchQuery] = useState("");

  // Single Student Registration Form States
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [enrollmentNumber, setEnrollmentNumber] = useState("");
  const [cgpa, setCgpa] = useState<number>(0.0);

  // Edit Student Modal State
  const [editingStudent, setEditingStudent] = useState<any | null>(null);
  const [editFormData, setEditFormData] = useState({
    full_name: "",
    enrollment_number: "",
    current_cgpa: 0.0,
    course: "",
    semester: "",
    department_name: "",
    graduation_year: 2026,
    dob: "",
    gender: "",
    city: "",
    linkedin_url: "",
    github_url: ""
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
        password,
        enrollment_number: enrollmentNumber,
        current_cgpa: cgpa
      };
      await api.createStudent(payload);
      setSuccessMsg(`Student profile '${fullName}' (${enrollmentNumber}) created successfully!`);
      
      setFullName("");
      setEmail("");
      setPassword("");
      setEnrollmentNumber("");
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
      enrollment_number: student.enrollment_number || "",
      current_cgpa: student.current_cgpa || 0.0,
      course: student.course || "",
      semester: student.semester || "",
      department_name: student.department || student.course || "",
      graduation_year: student.graduation_year || 2026,
      dob: student.dob || "",
      gender: student.gender || "",
      city: student.city || "",
      linkedin_url: student.linkedin_url || "",
      github_url: student.github_url || ""
    });
  };

  const handleSaveEditStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingStudent) return;

    setSavingEdit(true);
    setErrors([]);
    setSuccessMsg(null);

    // Optimistic UI update
    setStudents((prev) =>
      prev.map((s) =>
        s.id === editingStudent.id
          ? {
              ...s,
              full_name: editFormData.full_name,
              enrollment_number: editFormData.enrollment_number,
              current_cgpa: editFormData.current_cgpa,
              course: editFormData.course
            }
          : s
      )
    );

    try {
      await api.updateInstituteStudentProfile(editingStudent.id, editFormData);
      setSuccessMsg(`Student candidate '${editFormData.full_name}' updated successfully!`);
      setEditingStudent(null);
      await fetchStudents(false);
    } catch (err: any) {
      setErrors([err.message || "Failed to update student profile."]);
      await fetchStudents(false);
    } finally {
      setSavingEdit(false);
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

  // Filter students based on search query (Name, Enrollment Number, Course, College)
  const filteredStudents = students.filter((st) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    const name = (st.full_name || "").toLowerCase();
    const enroll = (st.enrollment_number || "").toLowerCase();
    const course = (st.course || "").toLowerCase();
    const dept = (st.department || "").toLowerCase();
    return name.includes(q) || enroll.includes(q) || course.includes(q) || dept.includes(q);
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
          <p className="text-slate-400 text-xs mt-1">Search enrolled students, edit candidate details, add single students, or import CSV rosters.</p>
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
        <div className="bg-red-950/40 border border-red-500/40 text-red-300 p-4 rounded-2xl text-xs space-y-1">
          <strong className="block mb-1">Notice / Issues:</strong>
          {errors.slice(0, 5).map((err, i) => (
            <p key={i}>• {err}</p>
          ))}
          {errors.length > 5 && <p className="text-[10px] text-slate-400">And {errors.length - 5} more issues...</p>}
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

            {/* Dynamic Search Bar (Search by Name, ENO, or Course/College) */}
            <div className="relative w-full md:w-72">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="🔍 Search name, ENO, course, college..."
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
          </div>
          
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold tracking-wider border-b border-slate-800">
                  <th className="py-4 px-6">Name</th>
                  <th className="py-4 px-6">Enrollment Number</th>
                  <th className="py-4 px-6">CGPA</th>
                  <th className="py-4 px-6">Skills / Status</th>
                  <th className="py-4 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredStudents.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-800/30 text-slate-300 font-medium transition-all">
                    <td className="py-4 px-6">
                      <div className="font-bold text-white">{st.full_name}</div>
                      <div className="text-[10px] text-slate-400">{st.course || st.department || "Computer Science"}</div>
                    </td>
                    <td className="py-4 px-6 font-mono text-slate-400">{st.enrollment_number}</td>
                    <td className="py-4 px-6 text-emerald-400 font-bold font-mono">{st.current_cgpa ? st.current_cgpa.toFixed(2) : "0.00"}</td>
                    <td className="py-4 px-6">
                      <span className="bg-purple-500/10 text-purple-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-purple-500/30">
                        {st.skills?.length || 0} Skills
                      </span>
                    </td>
                    <td className="py-4 px-6 text-right">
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
                    <td colSpan={5} className="text-center py-12 text-slate-500">
                      No matching student records found for "{searchQuery}".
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

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Course / Degree</label>
                  <input
                    type="text"
                    value={editFormData.course}
                    onChange={(e) => setEditFormData({ ...editFormData, course: e.target.value })}
                    placeholder="e.g. B.Tech Computer Science"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Semester</label>
                  <input
                    type="text"
                    value={editFormData.semester}
                    onChange={(e) => setEditFormData({ ...editFormData, semester: e.target.value })}
                    placeholder="e.g. Semester 6"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-300 mb-1">Graduation Year</label>
                  <input
                    type="number"
                    value={editFormData.graduation_year}
                    onChange={(e) => setEditFormData({ ...editFormData, graduation_year: parseInt(e.target.value) || 2026 })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 font-mono"
                  />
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
