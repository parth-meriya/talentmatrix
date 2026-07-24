"use client";

import React from "react";

interface WeakSkillClustersProps {
  clusters?: Array<{
    skill: string;
    affected_students_pct: string;
    category?: string;
  }>;
  title?: string;
}

export default function WeakSkillClusters({ clusters, title = "⚠️ Weak Skill Clusters Across Batches" }: WeakSkillClustersProps) {
  if (!clusters || clusters.length === 0) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
        <h2 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-2">
          {title}
        </h2>
        <div className="p-8 text-center bg-slate-950/80 border border-slate-800/80 rounded-2xl space-y-2">
          <span className="text-3xl block">💡</span>
          <h3 className="text-sm font-bold text-white">No Skill Gap Clusters Detected</h3>
          <p className="text-xs text-slate-400">
            Skill gap clusters will automatically generate here when candidate profile diagnostics run.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
      <h2 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-2">
        {title}
      </h2>

      <div className="space-y-3">
        {clusters.map((ws: any, idx: number) => (
          <div key={idx} className="bg-slate-950 border border-slate-800 p-4 rounded-2xl flex items-center justify-between hover:border-amber-500/40 transition-all">
            <div>
              <h3 className="text-xs font-bold text-white">{ws.skill}</h3>
              <span className="text-[10px] text-slate-500">Category: {ws.category || "Core Competency"}</span>
            </div>

            <div className="text-right">
              <span className="text-xs font-bold text-amber-400 font-mono block">{ws.affected_students_pct}</span>
              <span className="text-[9px] text-slate-500">Affected Candidates</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
