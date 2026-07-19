"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function ManageStudentsPage() {
  const { token } = useAuth();
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchStudents = async () => {
    try {
      setLoading(true);
      const data = await api.getInstituteStudents();
      setStudents(data);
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
    <div className="space-y-8">
      <div className="flex justify-between items-center flex-wrap gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">Student Roster</h1>
          <p className="text-slate-400 text-sm mt-1">Import new student lists, manage candidate profiles, download exports.</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => handleDownload("csv")}
            className="px-4 py-2 bg-slate-900 hover:bg-slate-850 border border-slate-800 text-slate-300 text-xs font-semibold rounded-lg transition-all"
          >
            📥 Export CSV
          </button>
          <button
            onClick={() => handleDownload("excel")}
            className="px-4 py-2 bg-slate-900 hover:bg-slate-850 border border-slate-800 text-slate-300 text-xs font-semibold rounded-lg transition-all"
          >
            📥 Export Excel
          </button>
        </div>
      </div>

      {successMsg && (
        <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 p-4 rounded-xl text-xs">
          {successMsg}
        </div>
      )}

      {errors.length > 0 && (
        <div className="bg-rose-500/10 border border-rose-500/20 text-rose-300 p-4 rounded-xl text-xs space-y-1">
          <strong className="block mb-1">Import Issues:</strong>
          {errors.slice(0, 5).map((err, i) => (
            <p key={i}>• {err}</p>
          ))}
          {errors.length > 5 && <p className="text-[10px] text-slate-500">And {errors.length - 5} more issues...</p>}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        
        {/* CSV Bulk Importer */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md h-fit">
          <h2 className="text-sm font-bold text-white mb-4 uppercase tracking-wider text-slate-400">Bulk Import</h2>
          <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-800 hover:border-emerald-500/50 rounded-xl p-6 cursor-pointer bg-slate-950 transition-all text-center group">
            <span className="text-3xl mb-2">📁</span>
            <span className="text-xs text-slate-300 font-semibold group-hover:text-emerald-400">
              {importing ? "Processing CSV..." : "Select CSV List"}
            </span>
            <span className="text-[10px] text-slate-500 mt-1 block">
              Headers: email, password, enrollment_number, full_name, cgpa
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

        {/* Datatable */}
        <div className="lg:col-span-3 bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md overflow-x-auto">
          <h2 className="text-sm font-bold text-white mb-4 uppercase tracking-wider text-slate-400">Student Roster</h2>
          
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-slate-500 uppercase font-bold tracking-wider">
                <th className="py-3 px-4">Name</th>
                <th className="py-3 px-4">Enrollment</th>
                <th className="py-3 px-4">CGPA</th>
                <th className="py-3 px-4">Skills count</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {students.map((st) => (
                <tr key={st.id} className="hover:bg-slate-950/40 text-slate-300 font-medium">
                  <td className="py-3 px-4 text-white font-bold">{st.full_name}</td>
                  <td className="py-3 px-4 font-mono">{st.enrollment_number}</td>
                  <td className="py-3 px-4 text-emerald-400 font-bold">{st.current_cgpa.toFixed(2)}</td>
                  <td className="py-3 px-4">{st.skills?.length || 0}</td>
                </tr>
              ))}
              {students.length === 0 && (
                <tr>
                  <td colSpan={4} className="text-center py-8 text-slate-500">
                    No enrolled student records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

      </div>
    </div>
  );
}
