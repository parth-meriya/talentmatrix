"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function ResumePage() {
  const { token } = useAuth();
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedResume, setSelectedResume] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const data = await api.getResumeHistory();
      setHistory(data);
      if (data.length > 0) {
        setSelectedResume(data[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load resume history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchHistory();
    }
  }, [token]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    
    const file = files[0];
    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    setError(null);

    try {
      const result = await api.uploadResume(formData);
      setHistory((prev) => [result, ...prev]);
      setSelectedResume(result);
    } catch (err: any) {
      setError(err.message || "Failed to upload and parse resume.");
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">AI Resume Analyzer</h1>
        <p className="text-slate-400 text-sm mt-1">Upload your resume to get instant overall feedback and parsed skill indexation.</p>
      </div>

      {error && (
        <div className="bg-rose-500/10 border border-rose-500/20 text-rose-300 p-4 rounded-xl text-xs">
          Error: {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Upload & History */}
        <div className="space-y-6">
          
          {/* Upload Card */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
            <h2 className="text-sm font-bold text-white mb-4 uppercase tracking-wider text-slate-400">Upload New Resume</h2>
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-800 hover:border-emerald-500/50 rounded-xl p-6 cursor-pointer bg-slate-950 transition-all group">
              <span className="text-3xl mb-2">📁</span>
              <span className="text-xs text-slate-300 font-semibold group-hover:text-emerald-400 transition-all">
                {uploading ? "Analyzing CV..." : "Select PDF or DOCX"}
              </span>
              <span className="text-[10px] text-slate-500 mt-1">Max upload limit 5MB</span>
              <input
                type="file"
                accept=".pdf,.docx"
                disabled={uploading}
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>
          </div>

          {/* History list */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
            <h2 className="text-sm font-bold text-white mb-4 uppercase tracking-wider text-slate-400">Upload History</h2>
            <div className="space-y-2 max-h-60 overflow-y-auto pr-2">
              {history.map((res) => (
                <button
                  key={res.id}
                  onClick={() => setSelectedResume(res)}
                  className={`w-full text-left p-3 rounded-lg border text-xs font-semibold transition-all flex justify-between items-center ${
                    selectedResume?.id === res.id
                      ? "bg-emerald-500/10 border-emerald-500 text-emerald-400"
                      : "bg-slate-950 border-slate-800 hover:bg-slate-800 text-slate-300"
                  }`}
                >
                  <span className="truncate">{res.file_name}</span>
                  <span className="text-[10px] text-slate-500">
                    {new Date(res.created_at).toLocaleDateString()}
                  </span>
                </button>
              ))}
              {history.length === 0 && (
                <p className="text-xs text-slate-500 text-center py-4">No uploads recorded yet.</p>
              )}
            </div>
          </div>

        </div>

        {/* AI Analysis Report Card */}
        <div className="lg:col-span-2">
          {selectedResume ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-6">
              
              <div className="flex justify-between items-start border-b border-slate-800 pb-4">
                <div>
                  <h2 className="text-xl font-bold text-white">{selectedResume.file_name}</h2>
                  <a
                    href={selectedResume.file_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs text-emerald-400 hover:underline mt-1 block"
                  >
                    Download CV File Link
                  </a>
                </div>
                <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 px-4 py-2 rounded-xl text-center">
                  <span className="block text-[10px] uppercase font-bold text-slate-500">Resume Score</span>
                  <span className="text-2xl font-black">{selectedResume.parsed_data?.overall_score}/100</span>
                </div>
              </div>

              {/* Skills */}
              <div>
                <h3 className="text-sm font-bold text-white mb-2">Indexed Profile Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {selectedResume.parsed_data?.skills?.map((sk: string) => (
                    <span
                      key={sk}
                      className="bg-slate-950 border border-slate-800 text-slate-300 text-xs px-3 py-1 rounded-full"
                    >
                      {sk}
                    </span>
                  ))}
                </div>
              </div>

              {/* Suggestions */}
              <div>
                <h3 className="text-sm font-bold text-white mb-2">🤖 AI Recommendations & Action Items</h3>
                <ul className="space-y-3">
                  {selectedResume.parsed_data?.feedback?.map((item: string, idx: number) => (
                    <li key={idx} className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs text-slate-300 flex gap-3 items-start">
                      <span className="text-emerald-500 mt-0.5">✔</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

            </div>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-500 shadow-md">
              <span className="text-4xl block mb-2">📄</span>
              Select or upload a resume to view AI evaluation scorecard results.
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
