"use client";

import React, { useState } from "react";
import { useAuth } from "@/context/AuthContext";

export default function LoginPage() {
  const [isStudent, setIsStudent] = useState(true);
  const [identifier, setIdentifier] = useState(""); // Email or Enrollment
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      if (isStudent) {
        await login({ enrollment_number: identifier, password });
      } else {
        await login({ email: identifier, password });
      }
    } catch (err: any) {
      setError(err.message || "Authentication failed. Check credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center px-4 relative overflow-hidden">
      {/* Background Gradients */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-teal-500/10 rounded-full blur-3xl pointer-events-none" />

      <div className="w-full max-w-md bg-slate-900/60 backdrop-blur-xl border border-slate-800 rounded-2xl p-8 shadow-2xl relative z-10">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-teal-400 tracking-tight">
            TalentMatrix
          </h1>
          <p className="text-slate-400 text-sm mt-2">
            Production-Ready AI Placement & Assessment Platform
          </p>
        </div>

        {/* Toggle Login Type */}
        <div className="flex bg-slate-950 p-1.5 rounded-lg mb-6 border border-slate-800">
          <button
            onClick={() => {
              setIsStudent(true);
              setIdentifier("");
              setError(null);
            }}
            className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${
              isStudent
                ? "bg-gradient-to-r from-emerald-500 to-teal-500 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Student Portal
          </button>
          <button
            onClick={() => {
              setIsStudent(false);
              setIdentifier("");
              setError(null);
            }}
            className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${
              !isStudent
                ? "bg-gradient-to-r from-emerald-500 to-teal-500 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Institute/Admin
          </button>
        </div>

        {error && (
          <div className="bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-2">
              {isStudent ? "Enrollment Number" : "Email Address"}
            </label>
            <input
              type={isStudent ? "text" : "email"}
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={isStudent ? "e.g., EN101" : "e.g., admin@technology.edu"}
              className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
            />
          </div>

          <div>
            <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-2">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white font-bold rounded-lg shadow-lg hover:shadow-emerald-500/10 transition-all duration-300 flex items-center justify-center text-sm disabled:opacity-50"
          >
            {submitting ? "Signing In..." : "Access Dashboard"}
          </button>
        </form>

        <div className="text-center mt-6 text-xs text-slate-500">
          Demo Student: <span className="text-slate-400 font-mono">EN101 / password123</span>
          <br />
          Demo Faculty: <span className="text-slate-400 font-mono">inst_admin@technology.edu / admin123</span>
        </div>
      </div>
    </div>
  );
}
