import React, { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { v4 as uuidv4 } from "uuid";
import MessageBubble from "./MessageBubble";

/*
 * ChatPanel.js  –  Main Chat Interface
 * ──────────────────────────────────────
 * STATE:
 *   messages          → array of {id, role, text, action, data, timestamp}
 *   input             → current text in the textarea
 *   loading           → true while waiting for backend response
 *   queryCount        → shown in header "N queries"
 *
 * FLOW:
 *   1. User types + presses Enter (or clicks send button)
 *   2. sendMessage() adds user message to state immediately (optimistic UI)
 *   3. axios.post("/chat", {...}) calls FastAPI → SK agent → Azure OpenAI
 *   4. Response comes back with {response, action, entity, fund_family, period, data}
 *   5. Bot message added to state → MessageBubble renders it with rich cards
 *
 * CONFIRM FLOW:
 *   When user clicks "Yes, Proceed" in a confirm bubble:
 *   handleConfirm() calls POST /chat/confirm → directly triggers the job
 *   without going through the LLM again (faster + more reliable)
 *
 * SESSION:
 *   Each chat session gets a UUID. Passed with every request so
 *   JobPlugin can filter job_history by session.
 *   upsertSession() tells App.js to add this session to the History panel.
 */

const WELCOME = {
  id: "welcome",
  role: "bot",
  text: "Hello! I'm your **Working Capital Billing Operations** AI assistant, powered by Microsoft Semantic Kernel.\n\nI can help you:\n• Generate WC unbilled reports for GPE, GCP, or ME\n• Look up fund family configurations and schedules\n• Validate report parameters before triggering\n• Track job execution history\n\nTry asking:\n• *\"Generate WC report for Japan Buyout\"*\n• *\"List all GCP fund families\"*\n• *\"Show ME report schedule\"*",
  action: "general",
  data: null,
  timestamp: new Date(),
};

export default function ChatPanel({ currentSessionId, setCurrentSessionId, upsertSession }) {
  const [messages,    setMessages]    = useState([WELCOME]);
  const [input,       setInput]       = useState("");
  const [loading,     setLoading]     = useState(false);
  const [queryCount,  setQueryCount]  = useState(0);
  const bottomRef = useRef(null);
  const inputRef  = useRef(null);

  // Generate session ID once
  const sessionId = useRef(currentSessionId || uuidv4());

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // Build conversation history for multi-turn context
  const buildHistory = useCallback(() =>
    messages
      .filter((m) => m.id !== "welcome")
      .slice(-12)
      .map((m) => ({ role: m.role === "bot" ? "assistant" : "user", content: m.text })),
    [messages]
  );

  const sendMessage = useCallback(async (text) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const sid = sessionId.current;

    // Register session in App.js history panel
    if (!currentSessionId) {
      setCurrentSessionId(sid);
      upsertSession({ id: sid, title: trimmed.slice(0, 45), timestamp: new Date() });
    }

    // Add user message immediately (optimistic)
    const userMsg = { id: uuidv4(), role: "user", text: trimmed, timestamp: new Date() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setQueryCount((c) => c + 1);

    try {
      const { data } = await axios.post("/chat", {
        message: trimmed,
        session_id: sid,
        conversation_history: buildHistory(),
      });

      const botMsg = {
        id:        uuidv4(),
        role:      "bot",
        text:      data.response || "I'm ready to help.",
        action:    data.action,
        entity:    data.entity,
        fundFamily:data.fund_family,
        period:    data.period,
        data:      data.data,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch {
      setMessages((prev) => [...prev, {
        id: uuidv4(), role: "bot",
        text: "⚠️ Cannot reach the backend. Make sure FastAPI is running on port 8000.\n\n```\nuvicorn main:app --reload --port 8000\n```",
        action: "error", data: null, timestamp: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  }, [loading, currentSessionId, buildHistory, setCurrentSessionId, upsertSession]);

  // Called by MessageBubble confirm button → POST /chat/confirm
  const handleConfirm = useCallback(async (entity, fundFamily, period) => {
    const sid = sessionId.current;
    setLoading(true);
    try {
      const { data } = await axios.post("/chat/confirm", {
        entity, fund_family: fundFamily, period, session_id: sid,
      });
      setMessages((prev) => [...prev, {
        id: uuidv4(), role: "bot",
        text: data.response,
        action: data.action,
        entity: data.entity,
        fundFamily: data.fund_family,
        period: data.period,
        data: data.data,
        timestamp: new Date(),
      }]);
    } catch {
      setMessages((prev) => [...prev, {
        id: uuidv4(), role: "bot",
        text: "❌ Failed to trigger job. Please try again.",
        action: "error", data: null, timestamp: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(input); }
  };

  return (
    <div className="chat-panel">
      {/* ── Header ── */}
      <div className="chat-header">
        <div className="chat-header-left">
          <div className="bot-avatar">✦</div>
          <div>
            <div className="chat-title">Working Capital Billing Operations</div>
            <div className="chat-subtitle">AI Powered Automation</div>
          </div>
        </div>
        <div className="chat-header-right">
          <span className="query-badge">{queryCount} {queryCount === 1 ? "query" : "queries"}</span>
          <button className="icon-btn">👤</button>
        </div>
      </div>

      {/* ── Messages ── */}
      <div className="chat-messages">
        <div className="chat-hint">Ask questions in plain English</div>

        {messages.map((msg) => (
          <MessageBubble
            key={msg.id}
            message={msg}
            onSend={sendMessage}
            onConfirm={handleConfirm}
          />
        ))}

        {loading && (
          <div className="msg-row bot">
            <div className="msg-avatar">✦</div>
            <div className="msg-bubble">
              <div className="typing">
                <span className="dot" /><span className="dot" /><span className="dot" />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* ── Input ── */}
      <div className="chat-input-wrap">
        <div className="chat-input-inner">
          <button className="attach-btn" title="Attach file">📎</button>
          <textarea
            ref={inputRef}
            className="chat-textarea"
            placeholder="Ask about reports, schedules, or billing..."
            value={input}
            rows={1}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            className="send-btn"
            disabled={!input.trim() || loading}
            onClick={() => sendMessage(input)}
            title="Send"
          >▲</button>
        </div>
      </div>
    </div>
  );
}
