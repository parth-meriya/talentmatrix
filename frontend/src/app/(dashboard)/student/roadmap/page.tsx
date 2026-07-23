"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function StudentRoadmapPage() {
  const { token } = useAuth();
  const [roadmaps, setRoadmaps] = useState<any[]>([]);
  const [activePathId, setActivePathId] = useState<number | null>(null);
  const [activePathDetails, setActivePathDetails] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [completingLessonId, setCompletingLessonId] = useState<number | null>(null);

  const fetchRoadmaps = async () => {
    try {
      setLoading(true);
      const res = await api.getRoadmaps();
      setRoadmaps(res || []);
      if (res && res.length > 0 && !activePathId) {
        setActivePathId(res[0].id);
      }
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPathDetails = async (pathId: number) => {
    try {
      const res = await api.getRoadmapDetails(pathId);
      setActivePathDetails(res);
    } catch (err: any) {
      console.error(err);
    }
  };

  useEffect(() => {
    if (token) {
      fetchRoadmaps();
    }
  }, [token]);

  useEffect(() => {
    if (activePathId) {
      fetchPathDetails(activePathId);
    }
  }, [activePathId]);

  const handleCompleteLesson = async (lessonId: number) => {
    setCompletingLessonId(lessonId);
    try {
      const res = await api.completeLesson(lessonId);
      alert(`🎉 ${res.message} (+${res.xp_earned} XP)`);

      // Refresh roadmap details & list
      if (activePathId) {
        await fetchPathDetails(activePathId);
      }
      await fetchRoadmaps();
    } catch (err: any) {
      alert("Failed to record lesson completion.");
    } finally {
      setCompletingLessonId(null);
    }
  };

  if (loading && roadmaps.length === 0) {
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
      <div className="bg-gradient-to-r from-emerald-900/60 via-slate-900/60 to-slate-900/60 border border-emerald-500/30 p-6 md:p-8 rounded-3xl flex justify-between items-center flex-wrap gap-4 shadow-2xl">
        <div>
          <div className="inline-flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-[10px] font-bold px-3 py-1 rounded-full mb-2 uppercase tracking-wider">
            🗺️ Personalized Learning Paths
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">Skill & Learning Roadmaps</h1>
          <p className="text-slate-400 text-xs mt-1">Step-by-step module roadmaps, curated resources, mini-projects, and XP rewards.</p>
        </div>
      </div>

      {/* Skill Tabs */}
      <div className="flex items-center gap-3 overflow-x-auto pb-2 border-b border-slate-800">
        {roadmaps.map((r) => (
          <button
            key={r.id}
            onClick={() => setActivePathId(r.id)}
            className={`px-5 py-2.5 rounded-2xl text-xs font-bold transition-all flex items-center gap-2 whitespace-nowrap cursor-pointer ${
              activePathId === r.id
                ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-lg shadow-emerald-950/40"
                : "bg-slate-900 border border-slate-800 text-slate-400 hover:text-white"
            }`}
          >
            <span>{r.skill_name}</span>
            <span className="text-[10px] bg-slate-950/80 px-2 py-0.5 rounded-full font-mono">
              {r.progress_percentage.toFixed(0)}%
            </span>
          </button>
        ))}
      </div>

      {/* Active Roadmap Container */}
      {activePathDetails && (
        <div className="space-y-8">
          {/* Path Meta Card */}
          <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Target Role</span>
              <h2 className="text-xl font-bold text-white">{activePathDetails.skill_name} — {activePathDetails.target_role}</h2>
              <p className="text-xs text-slate-400 mt-1">
                Category: <strong className="text-emerald-400">{activePathDetails.category}</strong> • Difficulty: <strong>{activePathDetails.difficulty}</strong>
              </p>
            </div>

            {/* Progress Bar */}
            <div className="bg-slate-950 border border-slate-800 p-4 rounded-2xl min-w-64 space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-slate-400 font-bold">Roadmap Progress</span>
                <span className="text-emerald-400 font-bold font-mono">{activePathDetails.progress_percentage.toFixed(0)}%</span>
              </div>
              <div className="w-full bg-slate-800 h-2.5 rounded-full overflow-hidden">
                <div
                  className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full transition-all duration-500"
                  style={{ width: `${activePathDetails.progress_percentage}%` }}
                />
              </div>
              <span className="text-[10px] text-slate-500 block text-right">
                {activePathDetails.completed_modules} of {activePathDetails.total_modules} Modules Completed
              </span>
            </div>
          </div>

          {/* Module Step-by-Step Tree */}
          <div className="space-y-6">
            {activePathDetails.modules?.map((mod: any, mIdx: number) => (
              <div
                key={mod.id}
                className={`border rounded-3xl p-6 transition-all ${
                  mod.is_completed
                    ? "bg-slate-900/40 border-emerald-500/30"
                    : mod.is_unlocked
                    ? "bg-slate-900/60 border-slate-800 shadow-xl"
                    : "bg-slate-950/40 border-slate-800/40 opacity-60"
                }`}
              >
                <div className="flex items-center justify-between flex-wrap gap-4 border-b border-slate-800/80 pb-4 mb-4">
                  <div className="flex items-center gap-3">
                    <span className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold font-mono ${
                      mod.is_completed ? "bg-emerald-500 text-slate-950" : mod.is_unlocked ? "bg-slate-800 text-white" : "bg-slate-900 text-slate-600"
                    }`}>
                      {mIdx + 1}
                    </span>
                    <div>
                      <h3 className="text-sm font-bold text-white flex items-center gap-2">
                        {mod.title}
                        {mod.is_completed && <span className="text-xs text-emerald-400">✓ Completed</span>}
                        {!mod.is_unlocked && <span className="text-xs text-slate-500">🔒 Locked</span>}
                      </h3>
                      <p className="text-xs text-slate-400">{mod.description}</p>
                    </div>
                  </div>

                  <span className="bg-purple-500/10 text-purple-300 border border-purple-500/30 text-[10px] font-bold px-3 py-1 rounded-full">
                    +{mod.xp_reward} XP Reward
                  </span>
                </div>

                {/* Lessons List */}
                <div className="space-y-3 pl-2 md:pl-11">
                  {mod.lessons?.map((l: any) => (
                    <div
                      key={l.id}
                      className="bg-slate-950 border border-slate-800/80 p-4 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-slate-700 transition-all"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-slate-200">{l.title}</span>
                          <span className="text-[9px] uppercase font-bold px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">
                            {l.content_type}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-400">{l.description}</p>
                        <span className="text-[10px] text-slate-500">⏱️ Est. Duration: {l.duration_minutes} mins</span>
                      </div>

                      <div className="flex items-center gap-3">
                        {l.resource_url && (
                          <a
                            href={l.resource_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="px-3.5 py-1.5 bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs font-semibold rounded-xl transition-all"
                          >
                            Open Resource 🔗
                          </a>
                        )}

                        <button
                          disabled={!mod.is_unlocked || l.is_completed || completingLessonId === l.id}
                          onClick={() => handleCompleteLesson(l.id)}
                          className={`px-4 py-1.5 text-xs font-bold rounded-xl transition-all cursor-pointer ${
                            l.is_completed
                              ? "bg-emerald-950/60 text-emerald-400 border border-emerald-500/40"
                              : mod.is_unlocked
                              ? "bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-950/40"
                              : "bg-slate-900 text-slate-600 cursor-not-allowed"
                          }`}
                        >
                          {l.is_completed ? "✓ Done" : completingLessonId === l.id ? "Saving..." : "Mark Complete 🎯"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
