"use client";

import React, { useEffect, useState } from "react";
import { api, getFileUrl } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function CompanyDocumentsPage() {
  const { token } = useAuth();
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showUpload, setShowUpload] = useState(false);
  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState("Verification Document");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const fetchDocs = async () => {
    try {
      setLoading(true);
      const res = await api.getCompanyDocuments();
      setDocuments(res || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchDocs();
  }, [token]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;

    setUploading(true);
    try {
      if (selectedFile) {
        await api.uploadCompanyDocumentMultipart(selectedFile, title.trim(), docType, "v1.0");
      } else {
        await api.uploadCompanyDocument({
          title: title.trim(),
          document_type: docType,
          file_url: `/static/documents/${title.toLowerCase().replace(/\s+/g, "_")}.pdf`,
          version: "v1.0"
        });
      }
      setTitle("");
      setSelectedFile(null);
      setShowUpload(false);
      await fetchDocs();
    } catch (e: any) {
      alert(e.message || "Failed to upload document.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">
            📁 Secure Enterprise Recruitment Document Repository
          </h1>
          <p className="text-xs text-slate-400 mt-1">Manage Offer Templates, Hiring Policies, Internship Letters, NDAs, Training Docs & JD Templates securely.</p>
        </div>

        <button
          onClick={() => setShowUpload(!showUpload)}
          className="px-6 py-3 bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white text-xs font-bold rounded-2xl shadow-lg transition-all cursor-pointer"
        >
          {showUpload ? "✕ Close Form" : "➕ Upload New Document"}
        </button>
      </div>

      {/* Upload Modal / Form */}
      {showUpload && (
        <form onSubmit={handleUpload} className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4 shadow-2xl">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">Upload Recruitment Document</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document Title e.g., 'Standard Offer Letter Template 2026'"
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500"
            />

            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500 cursor-pointer"
            >
              <option value="Verification Document">🛡️ Verification Document</option>
              <option value="Offer Template">📜 Offer Template</option>
              <option value="Hiring Policy">📋 Hiring Policy</option>
              <option value="Internship Letter">✉️ Internship Letter</option>
              <option value="NDA">🔒 Non-Disclosure Agreement (NDA)</option>
              <option value="Training Document">📘 Training Document</option>
              <option value="Company Brochure">🏢 Company Brochure</option>
              <option value="JD Template">💼 JD Template</option>
            </select>
            <input
              type="file"
              accept=".pdf,.docx,.png,.jpg,.jpeg,.webp"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="md:col-span-2 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2 text-xs text-slate-300"
            />
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="px-6 py-2.5 bg-amber-600 hover:bg-amber-500 text-white text-xs font-bold rounded-xl transition-all shadow-md cursor-pointer disabled:opacity-50"
          >
            {uploading ? "Uploading..." : "Upload Document 🚀"}
          </button>
        </form>
      )}

      {/* Document Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {documents.map((doc) => (
          <div key={doc.id} className="bg-slate-900/60 border border-slate-800 p-6 rounded-3xl space-y-3 shadow-xl">
            <div className="flex justify-between items-start">
              <span className="text-[10px] uppercase font-bold text-amber-400 bg-amber-500/10 px-2.5 py-1 rounded-full border border-amber-500/20">
                {doc.document_type}
              </span>
              <span className="text-[10px] text-slate-500 font-mono">{doc.version}</span>
            </div>

            <h3 className="text-sm font-bold text-white leading-snug">{doc.title}</h3>
            <p className="text-[10px] text-slate-400 font-mono">Secured • {(doc.file_size_bytes / 1024).toFixed(0)} KB</p>
            <a href={getFileUrl(doc.file_url)} target="_blank" rel="noopener noreferrer" className="inline-block text-xs text-amber-400 hover:underline">
              Open / Download Document
            </a>

            <div className="pt-2 border-t border-slate-800 flex gap-2">
              <a
                href={doc.file_url}
                target="_blank"
                rel="noreferrer"
                className="flex-1 text-center py-2 bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-200 text-xs font-semibold rounded-xl transition-all"
              >
                ⬇️ Download
              </a>
            </div>
          </div>
        ))}

        {documents.length === 0 && !loading && (
          <div className="col-span-3 text-center py-12 text-slate-500 text-xs bg-slate-900/40 border border-slate-800 rounded-3xl">
            No company documents uploaded yet. Click "Upload New Document" to add templates.
          </div>
        )}
      </div>
    </div>
  );
}
