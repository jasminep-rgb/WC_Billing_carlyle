import React, { useState } from "react";

export default function Settings() {
  const [saved, setSaved] = useState(false);

  return (
    <div className="page">
      <div className="page-title">Settings</div>

      {/* Azure config */}
      <div className="card" style={{ maxWidth: 640 }}>
        <div className="card-header">Azure OpenAI Configuration</div>
        <div className="card-body">
          <p style={{ fontSize: 13, color: "#64748b", marginBottom: 16, lineHeight: 1.6 }}>
            Edit <code style={{ background: "#f1f5f9", padding: "1px 6px", borderRadius: 4 }}>backend/.env</code> directly in VS Code.
            These 4 values come from <strong>Azure Portal → your OpenAI resource → Keys and Endpoint</strong>.
          </p>

          {[
            ["AZURE_OPENAI_API_KEY",     "Your API key (Key 1 or Key 2)",            "sk-or-azure-key…"],
            ["AZURE_OPENAI_ENDPOINT",    "Endpoint URL (include trailing slash)",     "https://YOUR-RESOURCE.openai.azure.com/"],
            ["AZURE_OPENAI_DEPLOYMENT",  "Deployment name from Azure OpenAI Studio",  "gpt-4o"],
            ["AZURE_OPENAI_API_VERSION", "API version",                               "2024-08-01-preview"],
          ].map(([key, hint, placeholder]) => (
            <div key={key} style={{ marginBottom: 16 }}>
              <label style={{ fontSize: 12, fontWeight: 700, color: "#475569", display: "block", marginBottom: 4 }}>
                {key}
              </label>
              <input
                type={key.includes("KEY") ? "password" : "text"}
                placeholder={placeholder}
                readOnly
                style={{ width: "100%", padding: "8px 12px", border: "1px solid #e2e6ed", borderRadius: 6, fontSize: 13, outline: "none", background: "#f8fafc", color: "#64748b" }}
              />
              <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 3 }}>{hint}</div>
            </div>
          ))}

          <div style={{ background: "#eff6ff", border: "1px solid #bfdbfe", borderRadius: 6, padding: 12, fontSize: 13, color: "#1d4ed8", marginTop: 8 }}>
            💡 After editing .env, restart the backend: <code>uvicorn main:app --reload --port 8000</code>
          </div>
        </div>
      </div>

      {/* SK architecture */}
      <div className="card" style={{ maxWidth: 640, marginTop: 0 }}>
        <div className="card-header">Microsoft Semantic Kernel Architecture</div>
        <div className="card-body">
          <table style={{ fontSize: 13, width: "100%", borderCollapse: "collapse" }}>
            {[
              ["Framework",   "Microsoft Semantic Kernel 1.14"],
              ["Agent Type",  "ChatCompletionAgent with FunctionChoiceBehavior.Auto"],
              ["AI Service",  "Azure OpenAI GPT-4o"],
              ["Plugin 1",    "WCReportPlugin — search_reports, list_all_fund_families, get_report_detail, validate_entity"],
              ["Plugin 2",    "JobPlugin — trigger_report_job, get_job_history, check_existing_report"],
              ["Plugin 3",    "ValidationPlugin — validate_report_request, get_entity_summary"],
              ["Database",    "SQLite (wc_reports.db) — 131 unique report configs"],
              ["Frontend",    "React 18 → axios → FastAPI → SK agent → Azure OpenAI"],
            ].map(([k, v]) => (
              <tr key={k} style={{ borderBottom: "1px solid #f1f5f9" }}>
                <td style={{ padding: "8px 0", color: "#64748b", width: 120, verticalAlign: "top", fontWeight: 600, fontSize: 12 }}>{k}</td>
                <td style={{ padding: "8px 0 8px 12px", color: "#1a202c", fontSize: 12 }}>{v}</td>
              </tr>
            ))}
          </table>
        </div>
      </div>

      {/* DB commands */}
      <div className="card" style={{ maxWidth: 640, marginTop: 0 }}>
        <div className="card-header">Database Commands</div>
        <div className="card-body">
          <p style={{ fontSize: 13, color: "#64748b", marginBottom: 10 }}>Re-import if the Excel file changes:</p>
          <pre style={{ background: "#1e293b", color: "#e2e8f0", padding: 14, borderRadius: 8, fontSize: 12, overflowX: "auto" }}>
{`cd backend
python init_db.py --excel WC_Unbill_Report_Schedule_Nonprod_Org_exp_Class.xlsx`}
          </pre>
        </div>
      </div>
    </div>
  );
}
