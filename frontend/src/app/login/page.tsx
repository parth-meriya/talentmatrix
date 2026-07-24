"use client";

import React, { useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";

export default function LoginPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [isStudent, setIsStudent] = useState(true);
  const [identifier, setIdentifier] = useState(""); // Email or Enrollment
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();

  // Registration Form State
  const [regData, setRegData] = useState({
    full_name: "",
    email: "",
    enrollment_number: "",
    institute_code: "",
    branch: "",
    password: ""
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setSubmitting(true);

    try {
      if (mode === "register") {
        const res = await api.registerStudent(regData);
        setSuccessMsg("Account created & linked via Institute Code! Redirecting...");
        if (typeof window !== "undefined" && res.access_token) {
          localStorage.setItem("tm_token", res.access_token);
          localStorage.setItem("tm_refresh_token", res.refresh_token);
          localStorage.setItem("tm_user", JSON.stringify({ role: res.role, email: res.email, user_id: res.user_id }));
          window.location.href = "/student";
        }
        return;
      }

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
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center px-4 py-8 relative overflow-hidden">
      {/* Background Gradients */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-teal-500/10 rounded-full blur-3xl pointer-events-none" />

      <div className="w-full max-w-md bg-slate-900/60 backdrop-blur-xl border border-slate-800 rounded-3xl p-8 shadow-2xl relative z-10">
        <div className="text-center mb-6">
          <img src="/logo.png" alt="TalentMatrix Logo" className="w-12 h-12 mx-auto mb-3 object-contain drop-shadow-md" />
          <h1 className="text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-teal-400 tracking-tight">
            TalentMatrix
          </h1>
          <p className="text-slate-400 text-xs mt-1.5">
            Production-Ready AI Placement & Assessment Platform
          </p>
        </div>

        {/* Toggle Login / Register */}
        <div className="flex bg-slate-950 p-1.5 rounded-xl mb-5 border border-slate-800 text-xs font-bold">
          <button
            onClick={() => {
              setMode("login");
              setError(null);
              setSuccessMsg(null);
            }}
            className={`flex-1 py-2 rounded-lg transition-all ${
              mode === "login"
                ? "bg-slate-800 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Sign In
          </button>
          <button
            onClick={() => {
              setMode("register");
              setError(null);
              setSuccessMsg(null);
            }}
            className={`flex-1 py-2 rounded-lg transition-all ${
              mode === "register"
                ? "bg-gradient-to-r from-emerald-500 to-teal-500 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Student Register (Join Code)
          </button>
        </div>

        {mode === "login" && (
          /* Toggle Login Role */
          <div className="flex bg-slate-950/60 p-1 rounded-lg mb-5 border border-slate-800 text-xs font-semibold">
            <button
              onClick={() => {
                setIsStudent(true);
                setIdentifier("");
                setError(null);
              }}
              className={`flex-1 py-1.5 rounded transition-all ${
                isStudent
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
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
              className={`flex-1 py-1.5 rounded transition-all ${
                !isStudent
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Institute Admin
            </button>
          </div>
        )}

        {error && (
          <div className="bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs px-4 py-3 rounded-xl mb-5">
            {error}
          </div>
        )}

        {successMsg && (
          <div className="bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs px-4 py-3 rounded-xl mb-5">
            {successMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "login" ? (
            <>
              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                  {isStudent ? "Enrollment Number" : "Email Address"}
                </label>
                <input
                  type={isStudent ? "text" : "email"}
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder={isStudent ? "e.g., EN101" : "e.g., admin@technology.edu"}
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                />
              </div>

              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                />
              </div>
            </>
          ) : (
            /* Student Self-Registration connected via Institute Code */
            <>
              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={regData.full_name}
                  onChange={(e) => setRegData({ ...regData, full_name: e.target.value })}
                  placeholder="e.g. Aarav Patel"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                />
              </div>

              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={regData.email}
                  onChange={(e) => setRegData({ ...regData, email: e.target.value })}
                  placeholder="e.g. aarav@student.edu"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                    Enrollment No
                  </label>
                  <input
                    type="text"
                    required
                    value={regData.enrollment_number}
                    onChange={(e) => setRegData({ ...regData, enrollment_number: e.target.value })}
                    placeholder="EN101"
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-emerald-400 text-xs font-extrabold uppercase tracking-wider mb-1">
                    🏫 Institute Code
                  </label>
                  <input
                    type="text"
                    required
                    value={regData.institute_code}
                    onChange={(e) => setRegData({ ...regData, institute_code: e.target.value })}
                    placeholder="INST-101"
                    className="w-full bg-slate-950 border border-emerald-500/50 text-emerald-300 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-400 transition-all placeholder-slate-600 font-mono font-bold"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                    Branch / Course
                  </label>
                  <input
                    type="text"
                    required
                    value={regData.branch}
                    onChange={(e) => setRegData({ ...regData, branch: e.target.value })}
                    placeholder="Computer Engineering"
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                    Password
                  </label>
                  <input
                    type="password"
                    required
                    value={regData.password}
                    onChange={(e) => setRegData({ ...regData, password: e.target.value })}
                    placeholder="••••••••"
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600"
                  />
                </div>
              </div>
            </>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white font-bold rounded-xl shadow-lg hover:shadow-emerald-500/10 transition-all duration-300 flex items-center justify-center text-xs disabled:opacity-50 cursor-pointer"
          >
            {submitting ? "Processing..." : mode === "register" ? "Register & Connect to Institute 🚀" : "Access Dashboard"}
          </button>
        </form>
      </div>
    </div>
  );
}
