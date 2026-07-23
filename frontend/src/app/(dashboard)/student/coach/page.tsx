"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function StudentCoachPage() {
  const { token } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  // AI Chat Widget State
  const [chatMessages, setChatMessages] = useState<Array<{ sender: "user" | "coach"; text: string; actions?: string[] }>>([
    {
      sender: "coach",
      text: "👋 Hello! I am your TalentMatrix AI Career Coach. I continuously analyze your profile, skills, test accuracy, and placement readiness. Ask me anything!",
      actions: ["Why is my verification score low?", "What should I learn next?", "Am I placement ready?"]
    }
  ]);
  const [inputQuery, setInputQuery] = useState("");
  const [chatting, setChatting] = useState(false);

  const fetchCoachData = async () => {
    try {
      setLoading(true);
      const res = await api.getCoachDashboard();
      setData(res);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchCoachData();
    }
  }, [token]);

  const handleSendMessage = async (queryText?: string) => {
    const q = (queryText || inputQuery).trim();
    if (!q) return;

    setChatMessages((prev) => [...prev, { sender: "user", text: q }]);
    if (!queryText) setInputQuery("");
    setChatting(true);

    try {
      const res = await api.askCoachChat(q);
      setChatMessages((prev) => [
        ...prev,
        {
          sender: "coach",
          text: res.answer,
          actions: res.suggested_actions
        }
      ]);
    } catch (err: any) {
      setChatMessages((prev) => [
        ...prev,
        {
          sender: "coach",
          text: "I encountered an issue querying your profile database records. Please try again shortly."
        }
      ]);
    } finally {
      setChatting(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-12 bg-slate-800 rounded-2xl w-1/3" />
        <div className="h-64 bg-slate-800 rounded-3xl" />
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-purple-900/60 via-slate-900/60 to-slate-900/60 border border-purple-500/30 p-6 md:p-8 rounded-3xl flex justify-between items-center flex-wrap gap-4 shadow-2xl">
        <div>
          <div className="inline-flex items-center gap-2 bg-purple-500/10 border border-purple-500/30 text-purple-300 text-[10px] font-bold px-3 py-1 rounded-full mb-2 uppercase tracking-wider">
            🤖 Personal AI Career Mentor
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">AI Career Coach Hub</h1>
          <p className="text-slate-400 text-xs mt-1">Real-time profile diagnostics, skill gap analysis, and grounded RAG mentor guidance.</p>
        </div>

        {/* Career Readiness Score Badge */}
        <div className="bg-slate-950/80 border border-purple-500/40 p-4 rounded-2xl text-center min-w-44 shadow-lg">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Career Readiness</span>
          <span className="text-3xl font-black text-purple-400 font-mono">{data?.readiness_score?.toFixed(1) || 0}%</span>
          <span className="text-[11px] font-bold text-emerald-400 block mt-0.5">{data?.readiness_badge || "Needs Improvement"}</span>
        </div>
      </div>

      {/* Main Grid: Insights & AI Chat */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Diagnostics & Recommendations */}
        <div className="lg:col-span-2 space-y-6">
          {/* Career Summary Card */}
          <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-3">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">📊 AI Diagnostic Summary</h2>
            <p className="text-xs text-slate-200 leading-relaxed">{data?.career_summary}</p>

            <div className="pt-2 flex items-center gap-4 text-xs font-semibold text-slate-400">
              <span>🎯 Eligible Drives: <strong className="text-emerald-400">{data?.placement_eligibility_count || 0} Companies</strong></span>
            </div>
          </div>

          {/* Strengths & Weaknesses Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Strengths */}
            <div className="bg-slate-900/60 border border-emerald-500/30 p-5 rounded-3xl shadow-xl space-y-3">
              <h3 className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-2">
                💪 Key Strengths
              </h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {data?.strengths?.map((s: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Weaknesses */}
            <div className="bg-slate-900/60 border border-amber-500/30 p-5 rounded-3xl shadow-xl space-y-3">
              <h3 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-2">
                ⚠️ Focus Areas & Gaps
              </h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {data?.weaknesses?.map((w: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-amber-400 font-bold">•</span>
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* AI Recommendations Items */}
          <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">🎯 Today's AI Recommendations</h2>

            <div className="space-y-3">
              {data?.recommendations?.map((r: any) => (
                <div key={r.id} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-purple-500/40 transition-all">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-white text-xs font-bold">{r.title}</span>
                      <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase border ${
                        r.priority === "high" ? "bg-red-500/10 text-red-300 border-red-500/30" : "bg-purple-500/10 text-purple-300 border-purple-500/30"
                      }`}>
                        {r.priority} priority
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-400">{r.description}</p>
                    <span className="text-[10px] text-purple-400 font-medium block">Reason: {r.reason}</span>
                  </div>

                  {r.action_url && (
                    <a
                      href={r.action_url}
                      className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold rounded-xl whitespace-nowrap transition-all shadow-md cursor-pointer"
                    >
                      Start Task 🚀
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Grounded AI Chat Assistant */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-2xl flex flex-col h-[650px]">
          <div className="border-b border-slate-800 pb-3 mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
                💬 Grounded RAG AI Coach
              </h3>
              <p className="text-[10px] text-slate-400">Answers strictly using live database records.</p>
            </div>
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
          </div>

          {/* Messages Stream */}
          <div className="flex-1 overflow-y-auto space-y-4 pr-1 text-xs">
            {chatMessages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${msg.sender === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`p-3.5 rounded-2xl max-w-[85%] leading-relaxed ${
                    msg.sender === "user"
                      ? "bg-purple-600 text-white font-medium rounded-br-none"
                      : "bg-slate-950 border border-slate-800 text-slate-200 rounded-bl-none whitespace-pre-line"
                  }`}
                >
                  {msg.text}
                </div>

                {/* Quick Action Chips */}
                {msg.actions && msg.actions.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2 max-w-[85%]">
                    {msg.actions.map((act, aIdx) => (
                      <button
                        key={aIdx}
                        onClick={() => handleSendMessage(act)}
                        className="text-[10px] bg-slate-800 hover:bg-purple-600/30 text-slate-300 hover:text-purple-300 border border-slate-700 hover:border-purple-500/40 px-2.5 py-1 rounded-full transition-all cursor-pointer"
                      >
                        ⚡ {act}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {chatting && (
              <div className="text-xs text-purple-400 font-medium animate-pulse">
                AI Coach is querying database records...
              </div>
            )}
          </div>

          {/* Input Box */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendMessage();
            }}
            className="mt-4 flex gap-2"
          >
            <input
              type="text"
              value={inputQuery}
              onChange={(e) => setInputQuery(e.target.value)}
              placeholder="Ask your AI Career Coach..."
              className="flex-1 bg-slate-950 border border-slate-800 text-white rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-500"
            />
            <button
              type="submit"
              disabled={chatting}
              className="px-4 py-2.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold rounded-xl transition-all shadow-md cursor-pointer"
            >
              Send 🚀
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
