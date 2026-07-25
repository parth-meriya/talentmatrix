"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import Link from "next/link";

interface GlobalSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function GlobalSearchModal({ isOpen, onClose }: GlobalSearchModalProps) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<any>(null);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        if (isOpen) onClose();
        else {
          // Open signal
        }
      }
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  const handleSearch = async (val: string) => {
    setQuery(val);
    if (!val.trim()) {
      setResults(null);
      return;
    }

    try {
      setLoading(true);
      const res = await api.getGlobalSearchResults(val);
      setResults(res.results);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-start justify-center pt-20 p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-2xl overflow-hidden shadow-2xl space-y-4 p-6">
        
        <div className="flex items-center gap-3 border-b border-slate-800 pb-4">
          <span className="text-xl">🔍</span>
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => handleSearch(e.target.value)}
            placeholder="Global Search (Students, Companies, Jobs, Assessments, Resumes)... [Esc to Close]"
            className="w-full bg-transparent text-sm text-white focus:outline-none placeholder-slate-500 font-medium"
          />
          <button onClick={onClose} className="text-slate-400 hover:text-white text-sm font-bold">✕</button>
        </div>

        {loading && (
          <div className="py-8 text-center text-xs text-emerald-400 animate-pulse">
            ⚡ Searching TalentMatrix Enterprise Database...
          </div>
        )}

        {results && (
          <div className="max-h-96 overflow-y-auto space-y-4 pr-1 text-xs">
            {/* Student Results */}
            {results.students?.length > 0 && (
              <div>
                <h4 className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-2">👤 Student Candidates</h4>
                <div className="space-y-1.5">
                  {results.students.map((item: any) => (
                    <Link
                      key={item.id}
                      href={item.url}
                      onClick={onClose}
                      className="block p-3 rounded-xl bg-slate-950 hover:bg-slate-800/80 border border-slate-800/60 transition-all space-y-1"
                    >
                      <p className="font-bold text-white text-sm">{item.title}</p>
                      <div className="flex flex-wrap gap-2 text-[11px]">
                        <span className="text-emerald-400 font-mono font-semibold">
                          E.No: {item.enrollment_number || "N/A"}
                        </span>
                        <span className="text-slate-400">|</span>
                        <span className="text-slate-300 font-medium">
                          College: {item.college_name || "TalentMatrix Institute"}
                        </span>
                      </div>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {/* Jobs Results */}
            {results.jobs?.length > 0 && (
              <div>
                <h4 className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-2">💼 Job Postings</h4>
                <div className="space-y-1.5">
                  {results.jobs.map((item: any) => (
                    <Link
                      key={item.id}
                      href={item.url}
                      onClick={onClose}
                      className="block p-3 rounded-xl bg-slate-950 hover:bg-slate-800/80 border border-slate-800/60 transition-all"
                    >
                      <p className="font-bold text-emerald-400">{item.title}</p>
                      <p className="text-[11px] text-slate-400">{item.subtitle}</p>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {/* Assessments Results */}
            {results.assessments?.length > 0 && (
              <div>
                <h4 className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-2">📝 Skill Assessments</h4>
                <div className="space-y-1.5">
                  {results.assessments.map((item: any) => (
                    <Link
                      key={item.id}
                      href={item.url}
                      onClick={onClose}
                      className="block p-3 rounded-xl bg-slate-950 hover:bg-slate-800/80 border border-slate-800/60 transition-all"
                    >
                      <p className="font-bold text-purple-400">{item.title}</p>
                      <p className="text-[11px] text-slate-400">{item.subtitle}</p>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {results.students?.length === 0 && results.jobs?.length === 0 && results.assessments?.length === 0 && (
              <p className="py-8 text-center text-slate-500 text-xs">No matching records found for "{query}".</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
