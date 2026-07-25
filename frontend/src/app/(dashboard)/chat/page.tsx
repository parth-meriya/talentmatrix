"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function RealTimeChatPage() {
  const { user, token } = useAuth();
  const [conversations, setConversations] = useState<any[]>([]);
  const [activePartner, setActivePartner] = useState<any>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [messageText, setMessageText] = useState("");
  const [loading, setLoading] = useState(true);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      const res = await api.getChatConversations();
      setConversations(res || []);
      if (res && res.length > 0 && !activePartner) {
        setActivePartner(res[0]);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) fetchConversations();
  }, [token]);

  useEffect(() => {
    if (token && activePartner) {
      api.getChatMessages(activePartner.partner_user_id)
        .then((res) => setMessages(res || []))
        .catch(console.error);
    }
  }, [token, activePartner]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!messageText.trim() || !activePartner) return;

    try {
      const msg = await api.sendChatMessage({
        receiver_user_id: activePartner.partner_user_id,
        message_text: messageText.trim()
      });
      setMessages((prev) => [...prev, msg]);
      setMessageText("");
    } catch (err: any) {
      alert(err.message || "Failed to send message.");
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex items-center justify-between">
        <div>
          <span className="text-[10px] uppercase font-bold text-emerald-400 tracking-widest bg-emerald-500/10 px-3 py-1 rounded-full border border-emerald-500/20">
            MODULE 27 • REAL-TIME CHAT
          </span>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight mt-2">
            💬 Enterprise Real-Time Messaging Console
          </h1>
          <p className="text-xs text-slate-400 mt-1">Direct messaging between Recruiters ↔ Students ↔ Institutes with read receipts, attachments & resume sharing.</p>
        </div>
      </div>

      {/* Main Messaging Container */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl grid grid-cols-1 md:grid-cols-3 h-[520px]">
        {/* Left: Conversation List */}
        <div className="border-r border-slate-800 p-4 space-y-3 overflow-y-auto">
          <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Conversations</h3>
          {conversations.map((conv) => {
            const isActive = activePartner?.partner_user_id === conv.partner_user_id;
            return (
              <div
                key={conv.partner_user_id}
                onClick={() => setActivePartner(conv)}
                className={`p-3 rounded-2xl border transition-all cursor-pointer ${
                  isActive
                    ? "bg-slate-800 border-emerald-500/50 text-white"
                    : "bg-slate-950/60 border-slate-800 text-slate-300 hover:bg-slate-800/60"
                }`}
              >
                <div className="flex justify-between items-center">
                  <p className="font-bold text-xs truncate max-w-[140px]">{conv.partner_email}</p>
                  <span className="text-[9px] uppercase font-bold text-emerald-400">{conv.partner_role}</span>
                </div>
                <p className="text-[11px] text-slate-400 truncate mt-1">{conv.last_message}</p>
              </div>
            );
          })}

          {conversations.length === 0 && !loading && (
            <p className="text-xs text-slate-500 text-center py-8">No active chat messages.</p>
          )}
        </div>

        {/* Right: Active Chat Window */}
        <div className="md:col-span-2 flex flex-col justify-between p-6 bg-slate-950/40">
          {activePartner ? (
            <>
              {/* Partner Header */}
              <div className="border-b border-slate-800 pb-3 flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-white">{activePartner.partner_email}</h3>
                  <span className="text-[10px] text-emerald-400 uppercase font-bold">Online • {activePartner.partner_role}</span>
                </div>
              </div>

              {/* Messages Body */}
              <div className="flex-1 overflow-y-auto py-4 space-y-3 pr-1">
                {messages.map((m) => {
                  const isMine = m.sender_user_id === user?.id;
                  return (
                    <div key={m.id} className={`flex ${isMine ? "justify-end" : "justify-start"}`}>
                      <div
                        className={`max-w-md p-3.5 rounded-2xl text-xs ${
                          isMine
                            ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white rounded-tr-none"
                            : "bg-slate-900 border border-slate-800 text-slate-200 rounded-tl-none"
                        }`}
                      >
                        <p>{m.message_text}</p>
                        {m.attachment_url && (
                          <a href={m.attachment_url} target="_blank" rel="noreferrer" className="mt-2 block text-[10px] underline font-bold">
                            📄 Download Attachment ({m.attachment_type})
                          </a>
                        )}
                        <span className="text-[9px] text-slate-400 block text-right mt-1">
                          {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Chat Input Bar */}
              <form onSubmit={handleSend} className="flex items-center gap-3 border-t border-slate-800 pt-3">
                <input
                  type="text"
                  value={messageText}
                  onChange={(e) => setMessageText(e.target.value)}
                  placeholder="Type your message..."
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
                <button
                  type="submit"
                  className="px-5 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl transition-all cursor-pointer"
                >
                  Send 🚀
                </button>
              </form>
            </>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-500 text-xs">
              Select a conversation from the left sidebar to start messaging.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
