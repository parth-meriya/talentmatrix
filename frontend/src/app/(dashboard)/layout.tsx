"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { getImageUrl } from "@/services/api";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
        return;
      }

      // Role-based route protection: Redirect users trying to access another role's dashboard routes
      const role = user.role;
      if (pathname.startsWith("/student") && role !== "student") {
        if (role === "recruiter") router.push("/recruiter");
        else if (role === "institute_admin") router.push("/institute");
        else if (role === "super_admin") router.push("/admin");
      } else if (pathname.startsWith("/recruiter") && role !== "recruiter") {
        if (role === "student") router.push("/student");
        else if (role === "institute_admin") router.push("/institute");
        else if (role === "super_admin") router.push("/admin");
      } else if (pathname.startsWith("/institute") && role !== "institute_admin") {
        if (role === "student") router.push("/student");
        else if (role === "recruiter") router.push("/recruiter");
        else if (role === "super_admin") router.push("/admin");
      } else if (pathname.startsWith("/admin") && role !== "super_admin") {
        if (role === "student") router.push("/student");
        else if (role === "recruiter") router.push("/recruiter");
        else if (role === "institute_admin") router.push("/institute");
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

  if (user.role === "student") {
    navItems = [
      { name: "My Overview", href: "/student", icon: "📊" },
      { name: "🤖 AI Career Coach", href: "/student/coach", icon: "🤖" },
      { name: "🗺️ Learning Roadmap", href: "/student/roadmap", icon: "🗺️" },
      { name: "🏆 XP & Leaderboard", href: "/student/gamification", icon: "🏆" },
      { name: "Placement Drives", href: "/student/placements", icon: "💼" },
      { name: "🏢 Job Opportunities", href: "/student/jobs", icon: "🏢" },
      { name: "Resume Analyzer", href: "/student/resume", icon: "📄" },
      { name: "Practice Tests", href: "/student/tests", icon: "📝" },
      { name: "Profile & Settings", href: "/student/profile", icon: "👤" }
    ];
  } else if (user.role === "institute_admin") {
    navItems = [
      { name: "Institute Overview", href: "/institute", icon: "📊" },
      { name: "📊 Skill Analytics", href: "/institute/analytics/skills", icon: "📊" },
      { name: "Placement Drives", href: "/institute/placements", icon: "💼" },
      { name: "Pending Profiles", href: "/institute/students/pending", icon: "🕒" },
      { name: "Resume Reviews", href: "/institute/resumes", icon: "📄" },
      { name: "Manage Students", href: "/institute/students", icon: "👥" },
      { name: "Assessments", href: "/institute/assessments", icon: "⚙️" },
      { name: "Profile & Settings", href: "/institute/profile", icon: "👤" }
    ];
  } else if (user.role === "super_admin") {
    navItems = [
      { name: "Manage Institutes", href: "/admin", icon: "🏫" },
      { name: "⚡ Learning Analytics", href: "/admin/analytics/learning", icon: "⚡" },
      { name: "Profile & Settings", href: "/admin/profile", icon: "👤" },
      { name: "Audit Logs", href: "/admin/logs", icon: "📋" }
    ];
  } else if (user.role === "recruiter") {
    navItems = [
      { name: "Recruiter Dashboard", href: "/recruiter", icon: "📊" },
      { name: "💼 Job Posts", href: "/recruiter/jobs", icon: "💼" },
      { name: "📈 Analytics", href: "/recruiter/analytics", icon: "📈" },
      { name: "🏢 Company Profile", href: "/recruiter/profile", icon: "🏢" }
    ];
  }

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      
      {/* Sidebar for Desktop */}
      <aside className="hidden md:flex md:w-64 md:flex-col bg-slate-900 border-r border-slate-800">
        <div className="flex items-center gap-2.5 h-16 px-5 border-b border-slate-800">
          <img src="/logo.png" alt="TalentMatrix Logo" className="h-8 w-8 object-contain rounded-xl bg-slate-950 p-1 border border-slate-800 shrink-0 shadow-sm" />
          {user?.institute_logo && (
            <img src={getImageUrl(user.institute_logo)} alt="Campus Logo" className="h-7 w-7 object-contain rounded-lg bg-slate-950 p-0.5 border border-slate-800 shrink-0" />
          )}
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

        <div className="p-4 border-t border-slate-800 bg-slate-900/50">
          <div className="flex items-center gap-3 mb-3">
            <div className="h-8 w-8 rounded-full bg-emerald-600 flex items-center justify-center text-white text-xs font-bold uppercase">
              {user.email[0]}
            </div>
            <div className="truncate">
              <p className="text-xs font-medium text-white truncate">{user.email}</p>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider">{user.role}</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="w-full text-left py-2 px-4 rounded-lg bg-slate-800 hover:bg-red-950/20 hover:text-red-400 border border-slate-700/50 text-xs font-medium text-slate-300 transition-all cursor-pointer"
          >
            🚪 Log Out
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

        <div className="p-4 border-t border-slate-800 bg-slate-900/50 absolute bottom-0 w-full">
          <div className="flex items-center gap-3 mb-3">
            <div className="h-8 w-8 rounded-full bg-emerald-600 flex items-center justify-center text-white text-xs font-bold uppercase">
              {user.email[0]}
            </div>
            <div className="truncate">
              <p className="text-xs font-medium text-white truncate">{user.email}</p>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider">{user.role}</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="w-full text-left py-2 px-4 rounded-lg bg-slate-800 hover:bg-red-950/20 hover:text-red-400 border border-slate-700/50 text-xs font-medium text-slate-300 transition-all cursor-pointer"
          >
            🚪 Log Out
          </button>
        </div>
      </div>
      
    </div>
  );
}
