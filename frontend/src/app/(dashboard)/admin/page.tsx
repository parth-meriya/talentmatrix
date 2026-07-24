"use client";

import React, { useState, useEffect } from "react";
import { api, getImageUrl } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import WeakSkillClusters from "@/components/WeakSkillClusters";

export default function AdminInstitutesPage() {
  const { token } = useAuth();
  const [institutes, setInstitutes] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  // Form states
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [address, setAddress] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminPassword, setAdminPassword] = useState("");
  const [adminName, setAdminName] = useState("");
  const [uploadingLogoId, setUploadingLogoId] = useState<number | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      const instData = await api.getAllInstitutes();
      const analyticsData = await api.getPlatformAnalytics();
      setInstitutes(instData);
      setAnalytics(analyticsData);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAdminLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>, instId: number) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    const file = files[0];
    
    setUploadingLogoId(instId);
    try {
      await api.uploadInstituteLogo(file, instId);
      await fetchData();
    } catch (err: any) {
      alert(err.message || "Failed to upload campus logo.");
    } finally {
      setUploadingLogoId(null);
    }
  };

  useEffect(() => {
    if (token) {
      fetchData();
    }
  }, [token]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        name,
        domain,
        address,
        admin_email: adminEmail,
        admin_password: adminPassword,
        admin_name: adminName
      };
      await api.createInstitute(payload);
      
      // Clean forms
      setName("");
      setDomain("");
      setAddress("");
      setAdminEmail("");
      setAdminPassword("");
      setAdminName("");
      setCreating(false);
      
      fetchData();
    } catch (err: any) {
      alert(err.message || "Failed to register institute.");
    }
  };

  if (loading && institutes.length === 0) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">System Tenancies</h1>
          <p className="text-slate-400 text-sm mt-1">Register campuses, establish primary institute administrators.</p>
        </div>
        {!creating ? (
          <button
            onClick={() => setCreating(true)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-all cursor-pointer"
          >
            🏫 Add Institute
          </button>
        ) : (
          <button
            onClick={() => setCreating(false)}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-all cursor-pointer"
          >
            View Active Tenancies
          </button>
        )}
      </div>

      {/* Mini Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Total Campus Tenancies</span>
          <p className="text-2xl font-extrabold text-white mt-2">{analytics?.total_institutes || institutes.length}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Total Platform Students</span>
          <p className="text-2xl font-extrabold text-emerald-400 mt-2">{analytics?.total_students || 0}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <span className="text-slate-500 text-xs uppercase font-bold tracking-wider">Platform Health</span>
          <p className="text-2xl font-extrabold text-teal-400 mt-2">Active</p>
        </div>
      </div>

      {!creating ? (
        /* Tenancies Table & Live Weak Skill Clusters Grid */
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md overflow-x-auto">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Active Campus Tenancies</h2>
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-500 uppercase font-bold tracking-wider">
                  <th className="py-3 px-4">Logo</th>
                  <th className="py-3 px-4">Campus Name</th>
                  <th className="py-3 px-4">Domain</th>
                  <th className="py-3 px-4">Address</th>
                  <th className="py-3 px-4">Subscription</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {institutes.map((inst) => (
                  <tr key={inst.id} className="hover:bg-slate-950/40 text-slate-300 font-medium">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className="h-10 w-10 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center overflow-hidden shrink-0">
                          {inst.logo_url ? (
                            <img src={getImageUrl(inst.logo_url)} alt={inst.name} className="w-full h-full object-contain p-0.5" />
                          ) : (
                            <span className="text-sm">🏫</span>
                          )}
                        </div>
                        <label className="text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 px-2 py-1 rounded cursor-pointer transition-all">
                          {uploadingLogoId === inst.id ? "..." : "Edit"}
                          <input type="file" accept="image/*" onChange={(e) => handleAdminLogoUpload(e, inst.id)} className="hidden" />
                        </label>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-white font-bold">{inst.name}</td>
                    <td className="py-3 px-4 font-mono">{inst.domain}</td>
                    <td className="py-3 px-4">{inst.address}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="bg-emerald-500/10 text-emerald-400 text-[10px] uppercase font-bold px-2 py-1 rounded border border-emerald-500/20 whitespace-nowrap inline-block">
                        {inst.subscription_status}
                      </span>
                    </td>
                  </tr>
                ))}
                {institutes.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-center py-8 text-slate-500">
                      No institutes found. Click 'Add Institute' to register.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Live Weak Skill Clusters Component */}
          <div>
            <WeakSkillClusters clusters={analytics?.weak_skill_clusters} title="⚠️ Platform Weak Skill Clusters" />
          </div>
        </div>
      ) : (
        /* Register Institute Form */
        <form onSubmit={handleRegister} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-6">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3">Tenancy Setup</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Campus Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Silicon Valley Institute of Technology"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Domain</label>
              <input
                type="text"
                required
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                placeholder="e.g., svit.edu"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-slate-400 text-xs font-semibold mb-2">Address</label>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="e.g., 200 Technology Way, San Jose, CA"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
          </div>

          <h3 className="text-sm font-bold text-white border-t border-slate-800 pt-6 pb-2 uppercase tracking-wider text-slate-400">Primary Administrator Credentials</h3>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Full Name</label>
              <input
                type="text"
                required
                value={adminName}
                onChange={(e) => setAdminName(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Email</label>
              <input
                type="email"
                required
                value={adminEmail}
                onChange={(e) => setAdminEmail(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Admin Password</label>
              <input
                type="password"
                required
                value={adminPassword}
                onChange={(e) => setAdminPassword(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white font-bold rounded-lg text-xs tracking-wider uppercase transition-all cursor-pointer"
          >
            Register Tenancy
          </button>
        </form>
      )}
    </div>
  );
}
