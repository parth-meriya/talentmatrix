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

  // Single Student Registration Form States
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [enrollmentNumber, setEnrollmentNumber] = useState("");
  const [cgpa, setCgpa] = useState<number>(0.0);

  const fetchStudents = async () => {
    try {
      setLoading(true);
      const data = await api.getInstituteStudents();
      setStudents(data || []);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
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

      fetchStudents();
    } catch (err: any) {
      setErrors([err.message || "Failed to register student candidate."]);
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
      fetchStudents();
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
          <p className="text-slate-400 text-xs mt-1">Add individual students, import bulk CSV rosters, and manage registered candidates.</p>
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
        <div className="lg:col-span-3 bg-slate-900/60 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl p-6">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">
            Enrolled Students ({students.length})
          </h2>
          
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold tracking-wider border-b border-slate-800">
                  <th className="py-4 px-6">Name</th>
                  <th className="py-4 px-6">Enrollment Number</th>
                  <th className="py-4 px-6">CGPA</th>
                  <th className="py-4 px-6">Skills Count</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {students.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-800/30 text-slate-300 font-medium transition-all">
                    <td className="py-4 px-6 text-white font-bold">{st.full_name}</td>
                    <td className="py-4 px-6 font-mono text-slate-400">{st.enrollment_number}</td>
                    <td className="py-4 px-6 text-emerald-400 font-bold font-mono">{st.current_cgpa ? st.current_cgpa.toFixed(2) : "0.00"}</td>
                    <td className="py-4 px-6">
                      <span className="bg-purple-500/10 text-purple-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-purple-500/30">
                        {st.skills?.length || 0} Skills
                      </span>
                    </td>
                  </tr>
                ))}
                {students.length === 0 && (
                  <tr>
                    <td colSpan={4} className="text-center py-12 text-slate-500">
                      No enrolled student records found. Click '➕ Add Single Student' or upload a CSV roster.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
