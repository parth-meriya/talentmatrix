"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function StudentGamificationPage() {
  const { token } = useAuth();
  const [profile, setProfile] = useState<any | null>(null);
  const [leaderboard, setLeaderboard] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchGamificationData = async () => {
    try {
      setLoading(true);
      const [pRes, lRes] = await Promise.all([
        api.getGamificationProfile(),
        api.getLeaderboard(10)
      ]);
      setProfile(pRes);
      setLeaderboard(lRes || []);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchGamificationData();
    }
  }, [token]);

  if (loading && !profile) {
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
      <div className="bg-gradient-to-r from-amber-900/60 via-slate-900/60 to-slate-900/60 border border-amber-500/30 p-6 md:p-8 rounded-3xl flex justify-between items-center flex-wrap gap-4 shadow-2xl">
        <div>
          <div className="inline-flex items-center gap-2 bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[10px] font-bold px-3 py-1 rounded-full mb-2 uppercase tracking-wider">
            🏆 Gamification & Rewards
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">XP Points & Leaderboard</h1>
          <p className="text-slate-400 text-xs mt-1">Track your XP growth, active learning streaks, unlocked badges, and campus rank.</p>
        </div>

        {/* XP & Level Cards */}
        <div className="flex items-center gap-4">
          <div className="bg-slate-950/80 border border-amber-500/40 p-4 rounded-2xl text-center min-w-32 shadow-lg">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">XP Points</span>
            <span className="text-3xl font-black text-amber-400 font-mono">{profile?.xp_points || 0}</span>
          </div>

          <div className="bg-slate-950/80 border border-purple-500/40 p-4 rounded-2xl text-center min-w-32 shadow-lg">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Level</span>
            <span className="text-3xl font-black text-purple-400 font-mono">Lvl {profile?.level || 1}</span>
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Streaks & Badges */}
        <div className="lg:col-span-2 space-y-6">
          {/* Active Streak Card */}
          <div className="bg-slate-900/60 border border-orange-500/30 p-6 rounded-3xl shadow-xl flex items-center justify-between">
            <div className="space-y-1">
              <span className="text-xs font-bold text-orange-400 uppercase tracking-wider block">🔥 Active Learning Streak</span>
              <h2 className="text-2xl font-black text-white">{profile?.streak_days || 1} Day Streak!</h2>
              <p className="text-xs text-slate-400">Complete at least 1 roadmap lesson daily to maintain your streak.</p>
            </div>
            <div className="text-4xl animate-bounce">🔥</div>
          </div>

          {/* Unlocked Badges */}
          <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">🌟 Unlocked Achievement Badges</h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
              {profile?.recent_badges?.map((b: any) => (
                <div key={b.id} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl flex items-center gap-3 hover:border-amber-500/40 transition-all">
                  <span className="text-3xl">{b.badge_icon || "🏆"}</span>
                  <div>
                    <h3 className="text-xs font-bold text-white">{b.title}</h3>
                    <p className="text-[10px] text-slate-400">{b.description}</p>
                    <span className="text-[9px] text-amber-400 font-mono block mt-1">Earned: {b.earned_at}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Daily & Weekly Goals */}
          <div className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">🎯 Learning Goals & Challenges</h2>

            <div className="space-y-3">
              {profile?.daily_goals?.map((g: any) => (
                <div key={g.id} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl flex items-center justify-between">
                  <div>
                    <span className="text-[10px] font-bold text-purple-400 uppercase tracking-wider block">{g.goal_type} Goal</span>
                    <h3 className="text-xs font-bold text-white">{g.title}</h3>
                  </div>

                  <span className={`text-xs font-bold font-mono px-3 py-1 rounded-full ${
                    g.is_completed ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30" : "bg-slate-800 text-slate-400"
                  }`}>
                    {g.is_completed ? "✓ Completed" : `${g.completed_count} / ${g.target_count}`}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Platform Leaderboard */}
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-2xl space-y-4">
          <h2 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-2">
            🏆 Top Learners Leaderboard
          </h2>

          <div className="space-y-3">
            {leaderboard.map((lb) => (
              <div
                key={lb.rank}
                className={`p-4 rounded-2xl border flex items-center justify-between gap-3 transition-all ${
                  lb.rank === 1
                    ? "bg-amber-500/10 border-amber-500/50 shadow-md shadow-amber-950/40"
                    : lb.rank === 2
                    ? "bg-slate-800/60 border-slate-700"
                    : lb.rank === 3
                    ? "bg-amber-950/40 border-amber-800/40"
                    : "bg-slate-950 border-slate-800/80"
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-black font-mono ${
                    lb.rank === 1 ? "bg-amber-400 text-slate-950" : "bg-slate-800 text-slate-300"
                  }`}>
                    #{lb.rank}
                  </span>
                  <div>
                    <h3 className="text-xs font-bold text-white">{lb.full_name}</h3>
                    <p className="text-[10px] text-slate-400 font-mono">{lb.enrollment_number}</p>
                  </div>
                </div>

                <div className="text-right">
                  <span className="text-xs font-bold text-amber-400 font-mono block">{lb.xp_points} XP</span>
                  <span className="text-[9px] text-slate-500">Lvl {lb.level} • 🔥 {lb.streak_days}d</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
