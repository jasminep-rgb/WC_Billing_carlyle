import React, { useState } from "react";

/*
 * MessageBubble.js  –  Chat Message Renderer
 * ────────────────────────────────────────────
 * Renders each chat message differently based on the `action` field
 * returned by the backend SK agent:
 *
 *   action = "show_reports"    → ReportCards (list of report configs from DB)
 *   action = "show_families"   → FamilyChips (clickable fund family pills)
 *   action = "trigger_confirm" → ConfirmCard (report details + Yes/Cancel buttons)
 *   action = "triggered"       → TriggeredCard (success card with file path)
 *   action = "show_jobs"       → JobTable (execution history table)
 *   action = "general"         → QuickActionButtons (suggestion chips)
 *   action = "error"           → plain red text
 *
 * Props:
 *   message   → {role, text, action, entity, fundFamily, period, data}
 *   onSend    → fn(text) — sends a message as if user typed it
 *   onConfirm → fn(entity, fundFamily, period) — triggers the job directly
 */

/* ── Simple markdown renderer ──────────────────────────────────── */
function renderMd(text) {
  if (!text) return null;
  return text.split("\n").map((line, i) => {
    const parts = line.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g).map((seg, j) => {
      if (seg.startsWith("**") && seg.endsWith("**"))
        return <strong key={j}>{seg.slice(2, -2)}</strong>;
      if (seg.startsWith("*")  && seg.endsWith("*") && seg.length > 2)
        return <em key={j}>{seg.slice(1, -1)}</em>;
      if (seg.startsWith("`")  && seg.endsWith("`") && seg.length > 2)
        return <code key={j} style={{ background: "#f1f5f9", padding: "1px 5px", borderRadius: 4, fontSize: "0.9em", fontFamily: "monospace" }}>{seg.slice(1, -1)}</code>;
      return seg;
    });

    if (line.startsWith("• ") || line.startsWith("- "))
      return <li key={i} style={{ marginLeft: 18 }}>{parts}</li>;
    return <span key={i}>{parts}{i < text.split("\n").length - 1 && <br />}</span>;
  });
}

/* ── Report Cards ───────────────────────────────────────────────── */
function ReportCards({ reports }) {
  if (!reports?.length) return <div style={{ fontSize: 13, color: "#64748b", marginTop: 8 }}>No report configurations found.</div>;
  const show = reports.slice(0, 6);
  return (
    <div className="report-cards">
      {show.map((r, i) => (
        <div key={i} className="report-card">
          <div className="report-card-head">
            <span>📄</span>
            <span>{r.unique_id}</span>
            <span className={`badge ${r.status?.toLowerCase()}`}>{r.status}</span>
          </div>
          <div className="report-card-body">
            {[
              ["Fund Family", r.fund_family],
              ["Entity",      r.entity],
              ["GL BU",       r.gl_bu],
              ["Frequency",   r.frequency],
              ["File Name",   r.file_name, true],
              ["Distribution",r.dist_list_ops],
            ].filter(([, v]) => v && v !== "nan" && v !== "").map(([label, val, mono]) => (
              <div key={label} className="rc-row">
                <span className="rc-label">{label}</span>
                <span className={`rc-value${mono ? " mono" : ""}`}>{val}</span>
              </div>
            ))}
          </div>
        </div>
      ))}
      {reports.length > 6 && (
        <div style={{ fontSize: 12, color: "#64748b", padding: "4px 2px" }}>
          +{reports.length - 6} more configurations
        </div>
      )}
    </div>
  );
}

/* ── Family Chips ───────────────────────────────────────────────── */
function FamilyChips({ families, entity, onSend }) {
  if (!families?.length) return null;
  return (
    <div className="family-list">
      {families.map((f, i) => {
        const name = f.fund_family || f;
        return (
          <span
            key={i}
            className="family-chip"
            onClick={() => onSend(`Generate WC report for ${name}${entity ? ` (${entity})` : ""}`)}
            title="Click to generate report"
          >
            {name}
          </span>
        );
      })}
    </div>
  );
}

/* ── Confirm Card ───────────────────────────────────────────────── */
function ConfirmCard({ reports, entity, fundFamily, period, onConfirm, onCancel }) {
  const [done, setDone] = useState(false);
  if (done) return null;

  return (
    <div style={{ marginTop: 10 }}>
      {reports && <ReportCards reports={reports.slice(0, 3)} />}
      <div className="action-btns">
        <button className="btn btn-success" onClick={() => { setDone(true); onConfirm(entity, fundFamily, period); }}>
          ✓ Yes, Generate for {period}
        </button>
        <button className="btn btn-outline" onClick={onCancel}>
          ✕ Cancel
        </button>
      </div>
    </div>
  );
}

/* ── Triggered Card ─────────────────────────────────────────────── */
function TriggeredCard({ jobs }) {
  if (!jobs?.length) return null;
  return (
    <div className="report-cards" style={{ marginTop: 10 }}>
      {jobs.map((j, i) => (
        <div key={i} className="report-card">
          <div className="report-card-head" style={{ background: "#15803d" }}>
            <span>🚀</span>
            <span>{j.unique_id}</span>
            <span className="badge triggered" style={{ marginLeft: "auto" }}>Triggered</span>
          </div>
          <div className="report-card-body">
            <div className="rc-row"><span className="rc-label">Fund Family</span><span className="rc-value">{j.fund_family}</span></div>
            <div className="rc-row"><span className="rc-label">Period</span><span className="rc-value">{j.period}</span></div>
            <div className="rc-row"><span className="rc-label">File Name</span><span className="rc-value mono">{j.file_name}</span></div>
            <div className="rc-row"><span className="rc-label">File Path</span><span className="rc-value mono">{j.file_path}</span></div>
            {j.distribution && j.distribution !== "nan" && (
              <div className="rc-row"><span className="rc-label">📧 Distribution</span><span className="rc-value">{j.distribution}</span></div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

/* ── Job History Table ──────────────────────────────────────────── */
function JobTable({ jobs }) {
  if (!jobs?.length)
    return <div style={{ fontSize: 13, color: "#64748b", marginTop: 8 }}>No jobs triggered yet in this session.</div>;
  return (
    <div style={{ overflowX: "auto", marginTop: 8 }}>
      <table className="job-table">
        <thead>
          <tr>
            <th>Unique ID</th><th>Fund Family</th><th>Period</th>
            <th>Status</th><th>Triggered At</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((j, i) => (
            <tr key={i}>
              <td className="mono">{j.unique_id}</td>
              <td>{j.fund_family}</td>
              <td>{j.period}</td>
              <td><span className="badge triggered">{j.status}</span></td>
              <td className="text-muted">{new Date(j.triggered_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ── Quick Actions (General/Welcome) ────────────────────────────── */
function QuickActions({ onSend }) {
  const suggestions = [
    "Generate WC report for Japan Buyout",
    "List all GCP fund families",
    "Show ME report schedule",
    "Run unbilled WC for Europe Buyout",
  ];
  return (
    <div className="action-btns" style={{ marginTop: 12, flexWrap: "wrap" }}>
      {suggestions.map((s) => (
        <button key={s} className="btn btn-outline" style={{ fontSize: 12 }} onClick={() => onSend(s)}>
          {s}
        </button>
      ))}
    </div>
  );
}

/* ── Main MessageBubble ─────────────────────────────────────────── */
export default function MessageBubble({ message, onSend, onConfirm }) {
  const { role, text, action, entity, fundFamily, period, data } = message;
  const isBot = role === "bot";

  return (
    <div className={`msg-row ${isBot ? "bot" : "user"}`}>
      <div className="msg-avatar">{isBot ? "✦" : "👤"}</div>
      <div className="msg-bubble">
        {/* Always render the text */}
        <div>{renderMd(text)}</div>

        {/* ── Rich content based on action ── */}

        {action === "show_reports" && data?.reports && (
          <ReportCards reports={data.reports} />
        )}

        {action === "show_families" && (
          <FamilyChips
            families={data?.fund_families || []}
            entity={entity}
            onSend={onSend}
          />
        )}

        {action === "trigger_confirm" && (
          <ConfirmCard
            reports={data?.reports}
            entity={entity}
            fundFamily={fundFamily}
            period={period}
            onConfirm={onConfirm}
            onCancel={() => onSend("Cancel")}
          />
        )}

        {action === "triggered" && data?.jobs && (
          <TriggeredCard jobs={data.jobs} />
        )}

        {action === "show_jobs" && (
          <JobTable jobs={data?.jobs} />
        )}

        {action === "general" && isBot && message.id === "welcome" && (
          <QuickActions onSend={onSend} />
        )}
      </div>
    </div>
  );
}
