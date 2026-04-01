import React, { useState } from "react";

/*
 * HistoryPanel.js  –  Right Side Panel
 * ──────────────────────────────────────
 * Shows chat session history passed down from App.js.
 * Clicking a session sets it as active (future: could reload messages).
 * Sessions are stored in App.js state (in-memory, not persisted).
 */
export default function HistoryPanel({ sessions, currentSessionId, setCurrentSessionId, onClose }) {
  const [search, setSearch] = useState("");
  const [tab,    setTab]    = useState("History");

  const filtered = sessions.filter((s) =>
    s.title?.toLowerCase().includes(search.toLowerCase())
  );

  const fmt = (ts) => {
    const diff = Math.floor((Date.now() - new Date(ts)) / 60000);
    if (diff < 1)  return "just now";
    if (diff < 60) return `${diff}m ago`;
    if (diff < 1440) return `${Math.floor(diff / 60)}h ago`;
    return new Date(ts).toLocaleDateString();
  };

  return (
    <div className="history-panel">
      {/* Header */}
      <div className="history-header">
        <div className="history-tabs">
          {["History", "Jobs"].map((t) => (
            <button key={t} className={`h-tab${tab === t ? " active" : ""}`} onClick={() => setTab(t)}>{t}</button>
          ))}
        </div>
        <button className="close-btn" onClick={onClose}>✕</button>
      </div>

      {/* Search */}
      <div className="history-search">
        <span className="search-ico">🔍</span>
        <input placeholder="Search sessions" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {/* List */}
      <div className="history-list">
        {tab === "History" ? (
          <>
            {filtered.length === 0 && (
              <div style={{ padding: 16, fontSize: 13, color: "#94a3b8", textAlign: "center" }}>
                No sessions yet — start chatting!
              </div>
            )}
            {filtered.length > 0 && (
              <>
                <div className="h-section-label">Today</div>
                {filtered.map((s) => (
                  <div
                    key={s.id}
                    className={`h-item${currentSessionId === s.id ? " active" : ""}`}
                    onClick={() => setCurrentSessionId(s.id)}
                  >
                    <span className="h-item-icon">💬</span>
                    <div className="h-item-text">
                      <div className="h-item-title">{s.title || "Untitled session"}</div>
                      <div className="h-item-time">• {fmt(s.timestamp)}</div>
                    </div>
                  </div>
                ))}
              </>
            )}
          </>
        ) : (
          <div style={{ padding: 14, fontSize: 13, color: "#64748b" }}>
            Switch to the Dashboard to see all triggered jobs across sessions.
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="history-footer">
        <button className="clear-btn">🗑 Clear history</button>
      </div>
    </div>
  );
}
