"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function TalentPoolsPage() {
  const { token } = useAuth();
  const [pools, setPools] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [tagInput, setTagInput] = useState("");

  const fetchPools = async () => {
    try {
      setLoading(true);
      const res = await api.getCompanyTalentPools();
      setPools(res || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchPools();
  }, [token]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;

    try {
      const tags = tagInput.split(",").map((t) => t.trim()).filter(Boolean);
      await api.createTalentPool({
        name: name.trim(),
        description,
        tags
      });
      setName("");
      setDescription("");
      setTagInput("");
      setShowCreate(false);
      await fetchPools();
    } catch (e: any) {
      alert(e.message || "Failed to create talent pool.");
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <span className="text-[10px] uppercase font-bold text-pink-400 tracking-widest bg-pink-500/10 px-3 py-1 rounded-full border border-pink-500/20">
            MODULE 24 • BOOKMARK & TALENT POOL
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            🏷️ Talent Pools & Shortlist Collections
          </h1>
          <p className="text-xs text-slate-400 mt-1">Bookmark high-potential candidates, tag skill profiles & organize talent collections (e.g. Frontend Pool, AI Engineers, 2027 Batch).</p>
        </div>

        <button
          onClick={() => setShowCreate(!showCreate)}
          className="px-6 py-3 bg-gradient-to-r from-pink-600 to-rose-600 hover:from-pink-500 hover:to-rose-500 text-white text-xs font-bold rounded-2xl shadow-lg transition-all cursor-pointer"
        >
          {showCreate ? "✕ Close Form" : "➕ Create Talent Pool"}
        </button>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <form onSubmit={handleCreate} className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4 shadow-2xl">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">Create New Talent Pool</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Pool Name e.g. 'Frontend AI Engineers Pool'"
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-pink-500"
            />
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description e.g. 'Top candidates for 2026 Batch'"
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-pink-500"
            />
            <input
              type="text"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              placeholder="Tags comma separated e.g. 'React, Next.js, High Potential'"
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-pink-500"
            />
          </div>

          <button
            type="submit"
            className="px-6 py-2.5 bg-pink-600 hover:bg-pink-500 text-white text-xs font-bold rounded-xl transition-all cursor-pointer"
          >
            Create Pool 🚀
          </button>
        </form>
      )}

      {/* Talent Pools Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {pools.map((pool) => (
          <div key={pool.id} className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl space-y-4 shadow-xl">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-extrabold text-white">{pool.name}</h3>
              <span className="text-[10px] text-pink-400 bg-pink-500/10 px-2.5 py-1 rounded-full border border-pink-500/20 font-bold">
                {pool.candidate_count} Candidates
              </span>
            </div>

            <p className="text-xs text-slate-400">{pool.description || "Talent pool collection."}</p>

            <div className="flex flex-wrap gap-1.5 pt-2">
              {pool.tags?.map((t: string, i: number) => (
                <span key={i} className="px-2 py-0.5 rounded-lg bg-slate-950 border border-slate-800 text-[10px] text-slate-300 font-semibold">
                  #{t}
                </span>
              ))}
            </div>
          </div>
        ))}

        {pools.length === 0 && !loading && (
          <div className="col-span-3 text-center py-12 text-slate-500 text-xs bg-slate-900/40 border border-slate-800 rounded-3xl">
            No talent pools created yet. Click "Create Talent Pool" to organize candidates.
          </div>
        )}
      </div>
    </div>
  );
}
