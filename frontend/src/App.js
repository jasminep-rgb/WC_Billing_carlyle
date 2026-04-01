import React, { useState } from "react";
import Sidebar from "./components/Sidebar";
import ChatPanel from "./components/ChatPanel";
import HistoryPanel from "./components/HistoryPanel";
import Dashboard from "./pages/Dashboard";
import BotScheduler from "./pages/BotScheduler";
import Settings from "./pages/Settings";
import "./App.css";

/*
 * App.js  –  Root Component
 * ──────────────────────────
 * Owns the top-level application state:
 *   activePage       → which page is showing (chat / dashboard / scheduler / settings)
 *   sessions         → array of past chat sessions for the History panel
 *   currentSessionId → the active session UUID
 *   showHistory      → whether the right History panel is open
 *
 * Renders:
 *   <Sidebar>      always visible on the left
 *   <ChatPanel>    main chat area (when activePage === "chat")
 *   <HistoryPanel> collapsible right panel (when showHistory === true)
 *   <Dashboard>    stats + tables page
 *   <BotScheduler> full schedule table page
 *   <Settings>     Azure config page
 */

export default function App() {
  const [activePage, setActivePage]         = useState("chat");
  const [sessions, setSessions]             = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [showHistory, setShowHistory]       = useState(true);

  // Called from ChatPanel when a new message starts a new session
  const upsertSession = (session) => {
    setSessions((prev) => {
      const exists = prev.find((s) => s.id === session.id);
      if (exists) return prev.map((s) => (s.id === session.id ? { ...s, ...session } : s));
      return [session, ...prev];
    });
  };

  return (
    <div className="app-root">
      <Sidebar activePage={activePage} setActivePage={setActivePage} />

      <main className="main-content">
        {activePage === "chat" && (
          <>
            <ChatPanel
              currentSessionId={currentSessionId}
              setCurrentSessionId={setCurrentSessionId}
              upsertSession={upsertSession}
            />
            {showHistory && (
              <HistoryPanel
                sessions={sessions}
                currentSessionId={currentSessionId}
                setCurrentSessionId={setCurrentSessionId}
                onClose={() => setShowHistory(false)}
              />
            )}
          </>
        )}
        {activePage === "dashboard" && <Dashboard />}
        {activePage === "scheduler" && <BotScheduler />}
        {activePage === "settings"  && <Settings />}
      </main>
    </div>
  );
}
