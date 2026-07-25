"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function CandidateComparisonPage() {
  const { token } = useAuth();
  const [students, setStudents] = useState<any[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [compareResult, setCompareResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token) {
      api.searchGlobalStudents()
        .then((res) => {
          const list = res.students || [];
          setStudents(list);
          if (list.length >= 2) {
            setSelectedIds([list[0].student_id, list[1].student_id]);
          }
        })
        .catch(console.error);
    }
  }, [token]);

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      alert("Please select at least 2 candidates to compare.");
      return;
    }

    try {
      setLoading(true);
      const res = await api.compareCandidates(selectedIds);
      setCompareResult(res);
    } catch (e: any) {
      alert(e.message || "Failed to generate candidate comparison.");
    } finally {
      setLoading(false);
    }
  };

  const toggleSelectStudent = (id: number) => {
    if (selectedIds.includes(id)) {
      setSelectedIds(selectedIds.filter((x) => x !== id));
    } else {
      if (selectedIds.length >= 4) {
        alert("You can compare up to 4 candidates at a time.");
        return;
      }
      setSelectedIds([...selectedIds, id]);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <span className="text-[10px] uppercase font-bold text-cyan-400 tracking-widest bg-cyan-500/10 px-3 py-1 rounded-full border border-cyan-500/20">
            MODULE 21 • AI CANDIDATE COMPARISON
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            ⚖️ Side-by-Side Candidate Evaluation & Best Fit AI Scoring
          </h1>
          <p className="text-xs text-slate-400 mt-1">Multi-vector side-by-side comparison across ATS resume score, verification standing, projects, certificates & placement readiness.</p>
        </div>

        <button
          onClick={handleCompare}
          disabled={loading || selectedIds.length < 2}
          className="px-6 py-3 bg-gradient-to-r from-cyan-600 to-teal-600 hover:from-cyan-500 hover:to-teal-500 text-white text-xs font-bold rounded-2xl shadow-lg transition-all cursor-pointer disabled:opacity-50"
        >
          {loading ? "⚙️ AI Comparing Candidates..." : "⚡ Generate Side-by-Side Comparison"}
        </button>
      </div>

      {/* Candidate Selector Bar */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl space-y-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Select Candidates to Compare (2 to 4 Students):</h3>
        <div className="flex flex-wrap gap-2">
          {students.map((st) => {
            const isSel = selectedIds.includes(st.student_id);
            return (
              <button
                key={st.student_id}
                onClick={() => toggleSelectStudent(st.student_id)}
                className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all cursor-pointer border ${
                  isSel
                    ? "bg-cyan-500/20 border-cyan-500 text-cyan-300 shadow-sm"
                    : "bg-slate-950 border-slate-800 text-slate-400 hover:text-white"
                }`}
              >
                {isSel ? "✓ " : "+ "}{st.full_name} ({st.branch})
              </button>
            );
          })}
        </div>
      </div>

      {/* Comparison Table Results */}
      {compareResult && (
        <div className="space-y-6">
          {/* Best Fit Banner */}
          <div className="bg-gradient-to-r from-emerald-950/60 via-slate-900 to-teal-950/60 border border-emerald-500/40 p-6 rounded-3xl shadow-xl flex items-center justify-between">
            <div>
              <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-wider">🏆 AI Best Fit Winner</span>
              <h2 className="text-xl font-extrabold text-white mt-1">{compareResult.best_fit_name}</h2>
              <p className="text-xs text-slate-300 mt-1">{compareResult.ai_comparative_summary}</p>
            </div>
          </div>

          {/* Comparison Matrix Table */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 overflow-x-auto shadow-2xl">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider">
                  <th className="py-3 px-4">Evaluation Criteria</th>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <th key={c.student_id} className={`py-3 px-4 ${c.student_id === compareResult.best_fit_student_id ? "text-emerald-400 font-extrabold" : "text-slate-200"}`}>
                      {c.full_name} {c.student_id === compareResult.best_fit_student_id && "🏆"}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">AI Match / Rec. Score</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-black text-sm text-emerald-400 font-mono">
                      {c.recommendation_score} / 100
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Branch & CGPA</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-semibold">{c.branch} ({c.cgpa} CGPA)</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Verification Standing</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-bold text-teal-400">{c.verification_score} / 100</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">ATS Resume Score</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-semibold">{c.resume_score}%</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Assessment Score Avg</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-semibold text-purple-400">{c.assessment_score}%</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Projects Portfolio</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-semibold">{c.projects_count} Projects</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Placement Readiness</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 font-bold text-emerald-400">{c.placement_readiness}</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">Top Verified Skills</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4">
                      <div className="flex flex-wrap gap-1">
                        {c.top_skills?.map((sk: string, i: number) => (
                          <span key={i} className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] text-slate-300">
                            {sk}
                          </span>
                        ))}
                      </div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-3 px-4 font-bold text-slate-400">AI Recommendation</td>
                  {compareResult.compared_candidates?.map((c: any) => (
                    <td key={c.student_id} className="py-3 px-4 text-xs font-bold text-slate-200">
                      {c.ai_recommendation}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
