"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function RecruitmentCalendarPage() {
  const { token } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);

  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState("Interview");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [description, setDescription] = useState("");

  const fetchEvents = async () => {
    try {
      setLoading(true);
      const res = await api.getRecruitmentEvents();
      setEvents(res || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchEvents();
  }, [token]);

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !startTime || !endTime) return;

    try {
      await api.createRecruitmentEvent({
        title: title.trim(),
        event_type: eventType,
        start_time: new Date(startTime).toISOString(),
        end_time: new Date(endTime).toISOString(),
        description: description.trim()
      });
      setTitle("");
      setDescription("");
      setShowAdd(false);
      await fetchEvents();
    } catch (e: any) {
      alert(e.message || "Failed to schedule event.");
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Top Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <span className="text-[10px] uppercase font-bold text-indigo-400 tracking-widest bg-indigo-500/10 px-3 py-1 rounded-full border border-indigo-500/20">
            MODULE 26 • COMPANY CALENDAR
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            📅 Enterprise Recruitment Calendar
          </h1>
          <p className="text-xs text-slate-400 mt-1">Schedule Technical Interviews, Campus Drives, Offer Expiries & Recruitment Events. Google & MS Calendar export ready.</p>
        </div>

        <div className="flex gap-3">
          <a
            href="http://localhost:8000/api/v1/companies/calendar/export.ics"
            target="_blank"
            rel="noreferrer"
            className="px-5 py-3 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-white text-xs font-bold rounded-2xl transition-all flex items-center gap-2"
          >
            <span>📥 Export to iCal / Google / MS Calendar</span>
          </a>
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-2xl shadow-lg transition-all cursor-pointer"
          >
            {showAdd ? "✕ Close Form" : "➕ Schedule Event"}
          </button>
        </div>
      </div>

      {/* Schedule Form Modal */}
      {showAdd && (
        <form onSubmit={handleAddEvent} className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4 shadow-2xl">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">Schedule New Recruitment Event</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Event Title e.g., 'Technical Interview - Candidate #10'"
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 cursor-pointer"
            >
              <option value="Interview">🎤 Technical Interview</option>
              <option value="Campus Drive">🏫 Campus Drive</option>
              <option value="Deadline">⏱ Application Deadline</option>
              <option value="Offer Expiry">📜 Offer Expiry</option>
              <option value="Event">🎉 Recruitment Event</option>
            </select>
            <input
              type="datetime-local"
              required
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
            <input
              type="datetime-local"
              required
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description or Video Meeting Link"
              className="md:col-span-2 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <button
            type="submit"
            className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl transition-all cursor-pointer"
          >
            Save Event 🚀
          </button>
        </form>
      )}

      {/* Events List */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
        <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Scheduled Recruitment Schedule</h3>
        <div className="space-y-3">
          {events.map((ev) => (
            <div key={ev.id} className="p-4 bg-slate-950 rounded-2xl border border-slate-800 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] uppercase font-bold text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded-full border border-indigo-500/20">
                    {ev.event_type}
                  </span>
                  <h4 className="text-sm font-bold text-white">{ev.title}</h4>
                </div>
                <p className="text-xs text-slate-400 mt-1">{ev.description || "Recruitment schedule"}</p>
              </div>

              <div className="text-right text-xs font-mono text-emerald-400">
                <p>{new Date(ev.start_time).toLocaleString()}</p>
              </div>
            </div>
          ))}

          {events.length === 0 && !loading && (
            <p className="text-xs text-slate-500 text-center py-8">No scheduled events. Click "Schedule Event" to add interviews or campus drives.</p>
          )}
        </div>
      </div>
    </div>
  );
}
