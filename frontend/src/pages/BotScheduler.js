import React, { useEffect, useState } from "react";
import axios from "axios";

/*
 * BotScheduler.js  –  Full Schedule Table
 * ──────────────────────────────────────────
 * Shows ALL 131 report configurations from the Excel file.
 * Fetches GET /reports (optionally filtered by entity).
 * Allows filtering by entity dropdown and text search.
 */
export default function BotScheduler() {
  const [reports,  setReports]  = useState([]);
  const [entity,   setEntity]   = useState("ALL");
  const [search,   setSearch]   = useState("");
  const [loading,  setLoading]  = useState(true);

  useEffect(() => {
    const url = entity === "ALL" ? "/reports" : `/reports?entity=${entity}`;
    setLoading(true);
    axios.get(url).then((r) => {
      setReports(r.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [entity]);

  const filtered = reports.filter((r) => {
    if (!search) return true;
    const s = search.toLowerCase();
    return (
      r.fund_family?.toLowerCase().includes(s) ||
      r.unique_id?.toLowerCase().includes(s) ||
      r.file_name?.toLowerCase().includes(s)
    );
  });

  return (
    <div className="page">
      <div className="page-title">Bot Scheduler</div>

      {/* Filters */}
      <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 16, flexWrap: "wrap" }}>
        <select
          value={entity}
          onChange={(e) => setEntity(e.target.value)}
          style={{ padding: "7px 12px", borderRadius: 6, border: "1px solid #e2e6ed", fontSize: 13, outline: "none" }}
        >
          <option value="ALL">All Entities</option>
          <option value="GPE">GPE – Global Private Equity</option>
          <option value="GCP">GCP – Global Credit Partners</option>
          <option value="ME">ME – Management Entity</option>
        </select>

        <input
          type="text"
          placeholder="Search fund family or unique ID..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ padding: "7px 12px", borderRadius: 6, border: "1px solid #e2e6ed", fontSize: 13, outline: "none", flex: 1, minWidth: 200 }}
        />

        <span style={{ fontSize: 12, color: "#64748b", white_space: "nowrap" }}>
          {filtered.length} of {reports.length} configurations
        </span>
      </div>

      <div className="card">
        <div className="card-header">WC Report Schedule — {entity === "ALL" ? "All Entities" : entity}</div>
        {loading ? (
          <div style={{ padding: 16, fontSize: 13, color: "#64748b" }}>Loading…</div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Entity</th>
                  <th>Fund Family</th>
                  <th>Unique ID</th>
                  <th>GL BU</th>
                  <th>PCBU</th>
                  <th>Frequency</th>
                  <th>Status</th>
                  <th>File Name</th>
                  <th>Distribution (Ops)</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr key={r.id}>
                    <td><strong>{r.entity}</strong></td>
                    <td>{r.fund_family}</td>
                    <td className="mono">{r.unique_id}</td>
                    <td className="text-muted">{r.gl_bu}</td>
                    <td className="text-muted">{r.pcbu}</td>
                    <td>{r.frequency}</td>
                    <td><span className={`badge ${r.status?.toLowerCase()}`}>{r.status}</span></td>
                    <td className="mono" style={{ maxWidth: 220, wordBreak: "break-all", fontSize: 11 }}>{r.file_name}</td>
                    <td className="text-muted" style={{ fontSize: 12, maxWidth: 180 }}>{r.dist_list_ops}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && (
              <div style={{ padding: 16, fontSize: 13, color: "#64748b", textAlign: "center" }}>
                No results for "{search}"
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
