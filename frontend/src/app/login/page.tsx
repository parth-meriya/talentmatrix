"use client";

import React, { useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";

const DEMO_PRESETS = {
  student: { label: "Student Portal", identifier: "EN101", password: "password123", inputType: "text", placeholder: "e.g., EN101", fieldLabel: "Enrollment Number" },
  institute: { label: "Institute Admin", identifier: "inst_admin@technology.edu", password: "password123", inputType: "email", placeholder: "e.g., inst_admin@technology.edu", fieldLabel: "Email Address" },
  recruiter: { label: "Recruiter Portal", identifier: "recruiter@techcorp.com", password: "password123", inputType: "email", placeholder: "e.g., recruiter@techcorp.com", fieldLabel: "Email Address" },
  super_admin: { label: "Super Admin", identifier: "admin@talentmatrix.com", password: "password123", inputType: "email", placeholder: "e.g., admin@talentmatrix.com", fieldLabel: "Email Address" },
} as const;

type LoginRoleKey = keyof typeof DEMO_PRESETS;

export default function LoginPage() {
  const [mode, setMode] = useState<"login" | "register" | "recruiter_register">("login");
  const [loginRole, setLoginRole] = useState<LoginRoleKey>("student");
  const [identifier, setIdentifier] = useState<string>(DEMO_PRESETS.student.identifier); // Email or Enrollment
  const [password, setPassword] = useState<string>(DEMO_PRESETS.student.password);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();

  // Student Registration Form State
  const [regData, setRegData] = useState({
    full_name: "",
    email: "",
    phone_number: "",
    enrollment_number: "",
    institute_code: "",
    branch: "",
    password: ""
  });

  // Recruiter Registration Form State
  const [recruiterData, setRecruiterData] = useState({
    full_name: "",
    email: "",
    password: "",
    company_name: "",
    company_registration_code: "",
    designation: "HR Manager",
    industry: "",
    company_website: ""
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

      if (mode === "recruiter_register") {
        const res = await api.registerRecruiter(recruiterData);
        setSuccessMsg("Company registered successfully! Redirecting...");
        if (typeof window !== "undefined" && res.access_token) {
          localStorage.setItem("tm_token", res.access_token);
          localStorage.setItem("tm_refresh_token", res.refresh_token);
          localStorage.setItem("tm_user", JSON.stringify({ role: res.role, email: res.email, user_id: res.user_id }));
          window.location.href = "/recruiter";
        }
        return;
      }

      const cleanId = identifier.trim();
      if (cleanId.includes("@")) {
        await login({ email: cleanId, password: password.trim() });
      } else {
        await login({ enrollment_number: cleanId, password: password.trim() });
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

        {/* Toggle Login / Student Register / Recruiter Register */}
        <div className="flex bg-slate-950 p-1.5 rounded-xl mb-5 border border-slate-800 text-xs font-bold">
          <button
            onClick={() => {
              setMode("login");
              setError(null);
              setSuccessMsg(null);
            }}
            className={`flex-1 py-2 rounded-lg transition-all cursor-pointer ${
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
            className={`flex-1 py-2 rounded-lg transition-all cursor-pointer ${
              mode === "register"
                ? "bg-gradient-to-r from-emerald-500 to-teal-500 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Student
          </button>
          <button
            onClick={() => {
              setMode("recruiter_register");
              setError(null);
              setSuccessMsg(null);
            }}
            className={`flex-1 py-2 rounded-lg transition-all cursor-pointer ${
              mode === "recruiter_register"
                ? "bg-gradient-to-r from-blue-500 to-indigo-500 text-white shadow-md"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Recruiter
          </button>
        </div>

        {mode === "login" && (
          /* Toggle Login Role with Pre-filled Demo Credentials */
          <div className="grid grid-cols-2 gap-1.5 bg-slate-950/60 p-1.5 rounded-xl mb-5 border border-slate-800 text-xs font-semibold">
            {(Object.keys(DEMO_PRESETS) as LoginRoleKey[]).map((roleKey) => {
              const preset = DEMO_PRESETS[roleKey];
              const active = loginRole === roleKey;
              return (
                <button
                  key={roleKey}
                  type="button"
                  onClick={() => {
                    setLoginRole(roleKey);
                    setIdentifier(preset.identifier);
                    setPassword(preset.password);
                    setError(null);
                  }}
                  className={`py-2 px-2 rounded-lg transition-all cursor-pointer ${
                    active
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 shadow-sm"
                      : "text-slate-400 hover:text-slate-200 border border-transparent"
                  }`}
                >
                  {preset.label}
                </button>
              );
            })}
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
                  {DEMO_PRESETS[loginRole].fieldLabel}
                </label>
                <input
                  type={DEMO_PRESETS[loginRole].inputType}
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder={DEMO_PRESETS[loginRole].placeholder}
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
          ) : mode === "recruiter_register" ? (
            /* Recruiter Registration Form */
            <>
              <div>
                <label className="block text-blue-400 text-xs font-extrabold uppercase tracking-wider mb-1">
                  🔑 One-Time Registration Code (From Super Admin)
                </label>
                <input
                  type="text"
                  required
                  value={recruiterData.company_registration_code}
                  onChange={(e) => setRecruiterData({ ...recruiterData, company_registration_code: e.target.value })}
                  placeholder="e.g. TM-NEXUS-8924"
                  className="w-full bg-slate-950 border border-blue-500/50 text-blue-300 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-400 transition-all placeholder-slate-600 font-mono font-bold uppercase tracking-wider"
                />
              </div>

              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  value={recruiterData.full_name}
                  onChange={(e) => setRecruiterData({ ...recruiterData, full_name: e.target.value })}
                  placeholder="e.g. Priya Sharma"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600"
                />
              </div>
              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">Work Email</label>
                <input
                  type="email"
                  required
                  value={recruiterData.email}
                  onChange={(e) => setRecruiterData({ ...recruiterData, email: e.target.value })}
                  placeholder="e.g. priya@techcorp.com"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">🏢 Company Name</label>
                  <input
                    type="text"
                    required
                    value={recruiterData.company_name}
                    onChange={(e) => setRecruiterData({ ...recruiterData, company_name: e.target.value })}
                    placeholder="TechCorp Inc."
                    className="w-full bg-slate-950 border border-blue-500/50 text-blue-300 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-400 transition-all placeholder-slate-600 font-bold"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">Designation</label>
                  <select
                    value={recruiterData.designation}
                    onChange={(e) => setRecruiterData({ ...recruiterData, designation: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all cursor-pointer"
                  >
                    <option value="HR Manager">HR Manager</option>
                    <option value="Technical Recruiter">Technical Recruiter</option>
                    <option value="Talent Acquisition Lead">Talent Acquisition Lead</option>
                    <option value="Hiring Manager">Hiring Manager</option>
                    <option value="CTO">CTO</option>
                    <option value="CEO">CEO</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">Industry</label>
                  <input
                    type="text"
                    value={recruiterData.industry}
                    onChange={(e) => setRecruiterData({ ...recruiterData, industry: e.target.value })}
                    placeholder="IT / Finance / etc."
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">Password</label>
                  <input
                    type="password"
                    required
                    value={recruiterData.password}
                    onChange={(e) => setRecruiterData({ ...recruiterData, password: e.target.value })}
                    placeholder="••••••••"
                    className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600"
                  />
                </div>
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

              <div>
                <label className="block text-slate-300 text-xs font-semibold uppercase tracking-wider mb-1">
                  📱 Mobile / Phone Number
                </label>
                <input
                  type="tel"
                  value={regData.phone_number}
                  onChange={(e) => setRegData({ ...regData, phone_number: e.target.value })}
                  placeholder="e.g. +91 9876543210"
                  className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-3.5 py-2.5 text-xs focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600 font-mono"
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
            className={`w-full py-3 text-white font-bold rounded-xl shadow-lg transition-all duration-300 flex items-center justify-center text-xs disabled:opacity-50 cursor-pointer ${
              mode === "recruiter_register"
                ? "bg-gradient-to-r from-blue-500 to-indigo-500 hover:from-blue-400 hover:to-indigo-400 hover:shadow-blue-500/10"
                : "bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 hover:shadow-emerald-500/10"
            }`}
          >
            {submitting ? "Processing..." : mode === "register" ? "Register & Connect to Institute 🚀" : mode === "recruiter_register" ? "Register Company & Start Hiring 🏢" : "Access Dashboard"}
          </button>
        </form>
      </div>
    </div>
  );
}
