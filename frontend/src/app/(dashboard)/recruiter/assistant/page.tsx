"use client";

import React, { useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function AIRecruiterAssistantPage() {
  const { token } = useAuth();
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState<Array<{ sender: "user" | "ai"; text: string }>>([
    {
      sender: "ai",
      text: "👋 Welcome to your AI Recruiter Assistant! I analyze job descriptions, student profiles, assessment results, verification scores, resumes, projects, certificates, and interview feedback from your TalentMatrix database. How can I assist your hiring decision today?"
    }
  ]);
  const [loading, setLoading] = useState(false);

  const presetQuestions = [
    "Which candidate should I hire?",
    "Compare top candidates for React Developer role",
    "Why is Candidate #1 better?",
    "Who has highest placement readiness?",
    "Who has strongest projects?",
    "Generate interview questions for Full Stack Engineer"
  ];

  const handleSend = async (customText?: string) => {
    const textToSend = customText || query;
    if (!textToSend.trim()) return;

    const userMsg = { sender: "user" as const, text: textToSend };
    setMessages((prev) => [...prev, userMsg]);
    setQuery("");
    setLoading(true);

    try {
      const res = await api.askAIRecruiterAssistant(textToSend);
      setMessages((prev) => [...prev, { sender: "ai", text: res.answer }]);
    } catch (e: any) {
      setMessages((prev) => [...prev, { sender: "ai", text: `⚠️ Error: ${e.message || "Failed to reach AI Recruiter Assistant."}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12 max-w-5xl mx-auto">
      {/* Top Header */}
      <div className="bg-gradient-to-r from-purple-950/40 via-indigo-950/30 to-slate-900 border border-purple-500/30 p-6 md:p-8 rounded-3xl flex items-center justify-between">
        <div>
          <span className="text-[10px] uppercase font-bold text-purple-400 tracking-widest bg-purple-500/10 px-3 py-1 rounded-full border border-purple-500/20">
            MODULE 20 • AI RECRUITER ASSISTANT
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            🤖 Executive AI Recruiter Copilot
          </h1>
          <p className="text-xs text-slate-400 mt-1">Deep context engine querying candidate scores, resumes, verification status & interview feedback.</p>
        </div>
      </div>

      {/* Preset Prompts */}
      <div className="flex flex-wrap gap-2">
        {presetQuestions.map((q, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(q)}
            className="px-3.5 py-1.5 rounded-full bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 hover:text-white text-xs transition-all cursor-pointer"
          >
            💬 {q}
          </button>
        ))}
      </div>

      {/* Chat Messages Console */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 h-[480px] flex flex-col justify-between shadow-2xl space-y-4">
        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-2xl p-4 rounded-2xl text-xs leading-relaxed whitespace-pre-wrap ${
                  m.sender === "user"
                    ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white rounded-tr-none shadow-md"
                    : "bg-slate-950 border border-purple-500/30 text-slate-100 rounded-tl-none shadow-md font-sans"
                }`}
              >
                {m.text}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-slate-950 border border-purple-500/30 p-4 rounded-2xl text-xs text-purple-400 animate-pulse">
                ⚙️ Analyzing candidate resumes, verification logs & interview feedback...
              </div>
            </div>
          )}
        </div>

        {/* Input Bar */}
        <div className="flex items-center gap-3 border-t border-slate-800 pt-4">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask AI Recruiter e.g., 'Generate interview feedback summary for Candidate #12'..."
            className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-purple-500 font-medium"
          />
          <button
            onClick={() => handleSend()}
            disabled={loading}
            className="px-6 py-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-xs font-bold rounded-xl transition-all shadow-lg cursor-pointer"
          >
            Send 🚀
          </button>
        </div>
      </div>
    </div>
  );
}
