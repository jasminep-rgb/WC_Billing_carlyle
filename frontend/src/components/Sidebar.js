import React from "react";

const NAV = [
  { id: "chat",      icon: "💬", label: "AI Chat Helper" },
  { id: "dashboard", icon: "📊", label: "Dashboard" },
  { id: "scheduler", icon: "🤖", label: "Bot Scheduler" },
  { id: "settings",  icon: "⚙️", label: "Settings" },
];

/*
 * Sidebar.js
 * ──────────
 * The dark left navigation panel (always visible).
 * Receives activePage + setActivePage from App.js.
 * Clicking a nav item calls setActivePage() which tells App.js
 * to swap the main content area to that page.
 */
export default function Sidebar({ activePage, setActivePage }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-tag">CARLYLE</div>
        <div className="brand-name">Working Capital</div>
      </div>

      <nav className="sidebar-nav">
        {NAV.map((item) => (
          <div
            key={item.id}
            className={`nav-item${activePage === item.id ? " active" : ""}`}
            onClick={() => setActivePage(item.id)}
          >
            <span className="nav-icon">{item.icon}</span>
            <span className="nav-label">{item.label}</span>
          </div>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="nav-item logout-item">
          <span className="nav-icon">🚪</span>
          <span className="nav-label">Log out</span>
        </div>
      </div>
    </aside>
  );
}
