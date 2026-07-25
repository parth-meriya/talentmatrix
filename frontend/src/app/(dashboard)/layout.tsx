"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { getImageUrl } from "@/services/api";

import GlobalSearchModal from "@/components/GlobalSearchModal";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
        return;
      }
    }
  }, [user, loading, pathname, router]);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-emerald-500 border-t-transparent" />
      </div>
    );
  }

  // Setup dynamic side navigation items based on User Role
  let navItems: { name: string; href: string; icon: string }[] = [];

  let profileHref = "/student/profile";
  if (user.role === "student") {
    profileHref = "/student/profile";
    navItems = [
      { name: "My Overview", href: "/student", icon: "📊" },
      { name: "🤖 AI Career Coach", href: "/student/coach", icon: "🤖" },
      { name: "🗺️ Learning Roadmap", href: "/student/roadmap", icon: "🗺️" },
      { name: "🏆 XP & Leaderboard", href: "/student/gamification", icon: "🏆" },
      { name: "Placement Drives", href: "/student/placements", icon: "💼" },
      { name: "🏢 Job Opportunities", href: "/student/jobs", icon: "🏢" },
      { name: "Resume Analyzer", href: "/student/resume", icon: "📄" },
      { name: "Practice Tests", href: "/student/tests", icon: "📝" },
      { name: "💬 Real-Time Chat", href: "/chat", icon: "💬" }
    ];
  } else if (user.role === "institute_admin") {
    profileHref = "/institute/profile";
    navItems = [
      { name: "Institute Overview", href: "/institute", icon: "📊" },
      { name: "📊 Skill Analytics", href: "/institute/analytics/skills", icon: "📊" },
      { name: "Placement Drives", href: "/institute/placements", icon: "💼" },
      { name: "Pending Profiles", href: "/institute/students/pending", icon: "🕒" },
      { name: "Resume Reviews", href: "/institute/resumes", icon: "📄" },
      { name: "Manage Students", href: "/institute/students", icon: "👥" },
      { name: "Assessments", href: "/institute/assessments", icon: "⚙️" },
      { name: "💬 Real-Time Chat", href: "/chat", icon: "💬" }
    ];
  } else if (user.role === "super_admin") {
    profileHref = "/admin/profile";
    navItems = [
      { name: "Manage Institutes", href: "/admin", icon: "🏫" },
      { name: "⚡ Learning Analytics", href: "/admin/analytics/learning", icon: "⚡" },
      { name: "🛡️ AI Fraud Detection", href: "/admin/fraud-detection", icon: "🛡️" },
      { name: "Audit Logs", href: "/admin/logs", icon: "📋" },
      { name: "💬 Real-Time Chat", href: "/chat", icon: "💬" }
    ];
  } else if (user.role === "recruiter") {
    profileHref = "/recruiter/profile";
    navItems = [
      { name: "Recruiter Dashboard", href: "/recruiter", icon: "📊" },
      { name: "🤖 AI Hiring Dashboard", href: "/recruiter/ai-dashboard", icon: "🤖" },
      { name: "🤖 AI Recruiter Assistant", href: "/recruiter/assistant", icon: "🤖" },
      { name: "⚖️ Candidate Compare", href: "/recruiter/candidates/compare", icon: "⚖️" },
      { name: "💼 Job Posts", href: "/recruiter/jobs", icon: "💼" },
      { name: "📁 Company Documents", href: "/recruiter/documents", icon: "📁" },
      { name: "🏷️ Talent Pools", href: "/recruiter/talent-pools", icon: "🏷️" },
      { name: "📅 Recruitment Calendar", href: "/recruiter/calendar", icon: "📅" },
      { name: "📈 Analytics", href: "/recruiter/analytics", icon: "📈" },
      { name: "💬 Real-Time Chat", href: "/chat", icon: "💬" }
    ];
  }

  const isProfileActive = pathname === profileHref;

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      <GlobalSearchModal isOpen={searchOpen} onClose={() => setSearchOpen(false)} />
      
      {/* Sidebar for Desktop */}
      <aside className="hidden md:flex md:w-64 md:flex-col bg-slate-900 border-r border-slate-800">
        <div className="flex items-center gap-2.5 h-16 px-5 border-b border-slate-800">
          <img
            src={user?.institute_logo ? getImageUrl(user.institute_logo) : "/logo.png"}
            alt="TalentMatrix Logo"
            className="h-8 w-8 object-contain rounded-xl bg-slate-950 p-1 border border-slate-800 shrink-0 shadow-sm"
          />
          <span className="text-base font-extrabold tracking-tight text-white truncate">
            TalentMatrix <span className="text-emerald-400 text-xs font-mono">AI</span>
          </span>
        </div>

        <nav className="flex-1 space-y-1 px-4 py-6 overflow-y-auto">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={`group flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-xl transition-all ${
                  isActive
                    ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white"
                    : "text-slate-400 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <span>{item.icon}</span>
                {item.name}
              </Link>
            );
          })}
        </nav>

        {/* Merged Bottom Left Profile Card */}
        <div className="p-4 border-t border-slate-800 bg-slate-900/50 space-y-2">
          <Link
            href={profileHref}
            title="Profile & Settings"
            className={`flex items-center justify-between gap-3 p-2.5 rounded-xl border transition-all cursor-pointer group ${
              isProfileActive
                ? "bg-slate-800 border-emerald-500/50 shadow-sm"
                : "bg-slate-950/60 border-slate-800 hover:bg-slate-800/80 hover:border-slate-700"
            }`}
          >
            <div className="flex items-center gap-2.5 truncate">
              <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center text-white text-xs font-black uppercase shrink-0 shadow-md">
                {user.email[0]}
              </div>
              <div className="truncate">
                <p className="text-xs font-bold text-white group-hover:text-emerald-400 transition-colors truncate">
                  {user.email}
                </p>
                <p className="text-[10px] text-emerald-400 font-extrabold uppercase tracking-wider">
                  {user.role.replace("_", " ")}
                </p>
              </div>
            </div>
            <span className="text-slate-400 group-hover:text-white text-xs shrink-0 transition-transform group-hover:scale-110">
              ⚙️
            </span>
          </Link>
          <button
            onClick={logout}
            className="w-full text-left py-2 px-3.5 rounded-xl bg-slate-800/60 hover:bg-red-950/30 hover:text-red-400 border border-slate-800 text-xs font-semibold text-slate-300 transition-all cursor-pointer flex items-center gap-2"
          >
            <span>🚪</span> Log Out
          </button>
        </div>
      </aside>

      {/* Main container */}
      <div className="flex-1 flex flex-col overflow-hidden">
        
        {/* Header bar */}
        <header className="flex items-center justify-between h-16 px-6 bg-slate-900 border-b border-slate-800 z-20">
          <button
            onClick={() => setMobileMenuOpen(true)}
            className="md:hidden p-2 -ml-2 text-slate-400 hover:text-white cursor-pointer"
          >
            ☰
          </button>

          <span className="text-sm font-semibold text-slate-300 capitalize">
            {user.role.replace("_", " ")} Portal
          </span>

          <div className="flex items-center gap-4">
            <button
              onClick={() => setSearchOpen(true)}
              className="hidden md:flex items-center gap-2 bg-slate-950 hover:bg-slate-800 border border-slate-800 px-3.5 py-1.5 rounded-xl text-xs text-slate-400 hover:text-white transition-all cursor-pointer"
            >
              <span>🔍</span> Search <span className="text-[10px] bg-slate-800 px-1.5 py-0.5 rounded text-slate-300 font-mono">Ctrl+K</span>
            </button>
            <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-widest hidden md:inline">
              TalentMatrix Core Online
            </span>
          </div>
        </header>

        {/* Content body */}
        <main className="flex-1 overflow-y-auto bg-slate-950 p-6 md:p-8">
          {children}
        </main>
      </div>

      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          onClick={() => setMobileMenuOpen(false)}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-30 md:hidden transition-opacity"
        />
      )}

      {/* Mobile Drawer Menu */}
      <div
        className={`fixed inset-y-0 left-0 w-64 bg-slate-900 border-r border-slate-800 z-40 transform transition-transform duration-300 md:hidden ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between gap-3 h-16 px-6 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 flex items-center justify-center rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-black">
              TM
            </div>
            <span className="text-lg font-bold tracking-tight text-white">TalentMatrix</span>
          </div>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="text-slate-400 hover:text-white text-lg cursor-pointer"
          >
            ✕
          </button>
        </div>

        <nav className="space-y-1 px-4 py-6 overflow-y-auto">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.name}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`group flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-xl transition-all ${
                  isActive
                    ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white"
                    : "text-slate-400 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <span>{item.icon}</span>
                {item.name}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 bg-slate-900/50 absolute bottom-0 w-full space-y-2">
          <Link
            href={profileHref}
            onClick={() => setMobileMenuOpen(false)}
            title="Profile & Settings"
            className={`flex items-center justify-between gap-3 p-2.5 rounded-xl border transition-all cursor-pointer group ${
              isProfileActive
                ? "bg-slate-800 border-emerald-500/50 shadow-sm"
                : "bg-slate-950/60 border-slate-800 hover:bg-slate-800/80 hover:border-slate-700"
            }`}
          >
            <div className="flex items-center gap-2.5 truncate">
              <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center text-white text-xs font-black uppercase shrink-0 shadow-md">
                {user.email[0]}
              </div>
              <div className="truncate">
                <p className="text-xs font-bold text-white group-hover:text-emerald-400 transition-colors truncate">
                  {user.email}
                </p>
                <p className="text-[10px] text-emerald-400 font-extrabold uppercase tracking-wider">
                  {user.role.replace("_", " ")}
                </p>
              </div>
            </div>
            <span className="text-slate-400 group-hover:text-white text-xs shrink-0">
              ⚙️
            </span>
          </Link>
          <button
            onClick={logout}
            className="w-full text-left py-2 px-3.5 rounded-xl bg-slate-800/60 hover:bg-red-950/30 hover:text-red-400 border border-slate-800 text-xs font-semibold text-slate-300 transition-all cursor-pointer flex items-center gap-2"
          >
            <span>🚪</span> Log Out
          </button>
        </div>
      </div>
      
    </div>
  );
}
