import React, { useEffect, useState } from "react";
import axios from "axios";

/*
 * Dashboard.js  –  Overview Page
 * ────────────────────────────────
 * On mount, fetches 3 endpoints in parallel:
 *   GET /dashboard/stats   → summary counts
 *   GET /reports           → all report configs (shown in table)
 *   GET /jobs              → all job history across all sessions
 *
 * Displays:
 *   - Stat cards: total, active, inactive, jobs today
 *   - Per-entity breakdown
 *   - Reports table (paginated by default 20)
 *   - Jobs table
 */
export default function Dashboard() {
  const [stats,   setStats]   = useState(null);
  const [reports, setReports] = useState([]);
  const [jobs,    setJobs]    = useState([]);
  const [loading, setLoading] = useState(true);
  const [entity,  setEntity]  = useState("ALL");
  const [skOn,    setSkOn]    = useState(false);

  useEffect(() => {
    Promise.all([
      axios.get("/dashboard/stats"),
      axios.get("/reports"),
      axios.get("/jobs"),
      axios.get("/"),
    ]).then(([s, r, j, root]) => {
      setStats(s.data);
      setReports(r.data);
      setJobs(j.data);
      setSkOn(root.data.sk_available ?? false);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const filtered = entity === "ALL" ? reports : reports.filter((r) => r.entity === entity);

  if (loading) return (
    <div className="page" style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
      <span style={{ color: "#64748b", fontSize: 14 }}>Loading dashboard…</span>
    </div>
  );

  return (
    <div className="page">
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
        <div className="page-title" style={{ margin: 0 }}>Dashboard</div>
        <span className={`sk-chip ${skOn ? "on" : "off"}`}>
          {skOn ? "✦ Semantic Kernel ON" : "⚠ Fallback Mode (set Azure key)"}
        </span>
      </div>

      {/* Stat cards */}
      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-label">Total Configurations</div>
          <div className="stat-value">{stats?.total_reports ?? "—"}</div>
          <div className="stat-sub">Across GPE · GCP · ME</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Active Reports</div>
          <div className="stat-value" style={{ color: "#16a34a" }}>{stats?.active ?? "—"}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Inactive Reports</div>
          <div className="stat-value" style={{ color: "#dc2626" }}>{stats?.inactive ?? "—"}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Total Jobs Run</div>
          <div className="stat-value">{stats?.total_jobs ?? 0}</div>
          <div className="stat-sub">{stats?.jobs_today ?? 0} today</div>
        </div>
      </div>

      {/* By entity */}
      {stats?.by_entity && (
        <div className="card">
          <div className="card-header">Reports by Entity</div>
          <div className="card-body" style={{ display: "flex", gap: 32, flexWrap: "wrap" }}>
            {stats.by_entity.map((e) => (
              <div key={e.entity} style={{ textAlign: "center" }}>
                <div style={{ fontSize: 28, fontWeight: 700, color: "#0f2240" }}>{e.count}</div>
                <div style={{ fontSize: 12, color: "#64748b", marginTop: 2 }}>{e.entity}</div>
                <div style={{ fontSize: 11, color: "#16a34a" }}>{e.active_count} active</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Reports table */}
      <div className="card">
        <div className="card-header">
          <span>Report Configurations ({filtered.length})</span>
          <select
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            style={{ padding: "5px 10px", borderRadius: 6, border: "1px solid #e2e6ed", fontSize: 13, outline: "none" }}
          >
            <option value="ALL">All Entities</option>
            <option value="GPE">GPE</option>
            <option value="GCP">GCP</option>
            <option value="ME">ME</option>
          </select>
        </div>
        <div style={{ overflowX: "auto" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Entity</th><th>Fund Family</th><th>Unique ID</th>
                <th>Frequency</th><th>Status</th><th>Distribution</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 30).map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.entity}</strong></td>
                  <td>{r.fund_family}</td>
                  <td className="mono">{r.unique_id}</td>
                  <td>{r.frequency}</td>
                  <td><span className={`badge ${r.status?.toLowerCase()}`}>{r.status}</span></td>
                  <td className="text-muted" style={{ fontSize: 12 }}>{r.dist_list_ops}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {filtered.length > 30 && (
            <div style={{ padding: "10px 18px", fontSize: 13, color: "#64748b" }}>
              Showing 30 of {filtered.length}. Use Bot Scheduler page to see all.
            </div>
          )}
        </div>
      </div>

      {/* Jobs table */}
      <div className="card">
        <div className="card-header">Job Execution History ({jobs.length})</div>
        {jobs.length === 0 ? (
          <div style={{ padding: 16, fontSize: 13, color: "#64748b" }}>
            No jobs triggered yet. Use the AI Chat to generate reports.
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="data-table">
              <thead>
                <tr><th>Entity</th><th>Fund Family</th><th>Unique ID</th><th>Period</th><th>Status</th><th>Triggered At</th></tr>
              </thead>
              <tbody>
                {jobs.map((j) => (
                  <tr key={j.id}>
                    <td>{j.entity}</td>
                    <td>{j.fund_family}</td>
                    <td className="mono">{j.unique_id}</td>
                    <td>{j.period}</td>
                    <td><span className="badge triggered">{j.status}</span></td>
                    <td className="text-muted">{new Date(j.triggered_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
