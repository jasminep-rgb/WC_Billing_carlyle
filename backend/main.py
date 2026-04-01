"""
main.py  –  FastAPI Application
================================
REST API server connecting the React frontend to the SK agent and SQLite.

ENDPOINTS:
  POST /chat               → Main chat endpoint → calls SK agent
  POST /chat/confirm       → User confirmed report trigger → runs job directly
  GET  /reports            → List report configs (filterable)
  GET  /reports/entities   → List entities [GPE, GCP, ME]
  GET  /reports/families   → List fund families (optionally by entity)
  GET  /jobs               → Job execution history
  GET  /dashboard/stats    → Counts for dashboard cards

HOW FRONTEND CONNECTS TO BACKEND:
  React runs on port 3000.
  In package.json: "proxy": "http://localhost:8000"
  This means any axios.get("/reports") in React automatically hits
  http://localhost:8000/reports — no CORS issues in development.
  The CORS middleware below handles direct calls and production use.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from dotenv import load_dotenv
load_dotenv()

from database import get_db
from sk_agent import SemanticKernelAgent
import uuid
from datetime import datetime

app = FastAPI(title="WC Billing Operations – Agentic AI API", version="2.0.0")

# CORS — allows React (port 3000) to call this FastAPI (port 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single shared agent instance (loads SK + registers plugins once)
agent = SemanticKernelAgent()


# ── Request / Response Models ──────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    conversation_history: Optional[List[dict]] = []

class ConfirmRequest(BaseModel):
    entity: str
    fund_family: str
    period: str
    session_id: str


# ── Chat Endpoints ─────────────────────────────────────────────────────────────

@app.post("/chat")
async def chat(req: ChatRequest):
    """
    Main chat endpoint. Called by React ChatPanel on every user message.
    1. Assigns a session_id if not provided
    2. Passes message + history to SemanticKernelAgent
    3. Returns structured JSON: {response, action, entity, fund_family, period, data}
    """
    session_id = req.session_id or str(uuid.uuid4())
    result = await agent.process_message(
        message=req.message,
        session_id=session_id,
        history=req.conversation_history or []
    )
    return {**result, "session_id": session_id}


@app.post("/chat/confirm")
async def confirm_trigger(req: ConfirmRequest):
    """
    Called when user clicks 'Yes, Proceed' confirm button in the frontend.
    Bypasses the LLM and directly triggers the job via JobPlugin.
    """
    result = await agent.confirm_and_trigger(
        entity=req.entity,
        fund_family=req.fund_family,
        period=req.period,
        session_id=req.session_id,
    )
    return {**result, "session_id": req.session_id}


# ── Report Config Endpoints ────────────────────────────────────────────────────

@app.get("/reports")
def get_reports(
    entity: Optional[str] = None,
    fund_family: Optional[str] = None,
    status: Optional[str] = None
):
    """Used by Dashboard and BotScheduler pages in React."""
    db = get_db()
    q = "SELECT * FROM wc_reports WHERE 1=1"
    params = []
    if entity:
        q += " AND UPPER(entity)=UPPER(?)"
        params.append(entity)
    if fund_family:
        q += " AND LOWER(fund_family) LIKE LOWER(?)"
        params.append(f"%{fund_family}%")
    if status:
        q += " AND status=?"
        params.append(status)
    q += " ORDER BY entity, fund_family, unique_id"
    rows = db.execute(q, params).fetchall()
    db.close()
    return [dict(r) for r in rows]


@app.get("/reports/entities")
def get_entities():
    db = get_db()
    rows = db.execute("SELECT DISTINCT entity FROM wc_reports ORDER BY entity").fetchall()
    db.close()
    return [r["entity"] for r in rows]


@app.get("/reports/families")
def get_families(entity: Optional[str] = None):
    db = get_db()
    if entity:
        rows = db.execute(
            "SELECT DISTINCT fund_family FROM wc_reports WHERE UPPER(entity)=UPPER(?) ORDER BY fund_family",
            (entity,)
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT DISTINCT fund_family, entity FROM wc_reports ORDER BY entity, fund_family"
        ).fetchall()
    db.close()
    return [dict(r) for r in rows if r["fund_family"]]


# ── Job History Endpoints ──────────────────────────────────────────────────────

@app.get("/jobs")
def get_jobs(session_id: Optional[str] = None, limit: int = 50):
    db = get_db()
    if session_id:
        rows = db.execute(
            "SELECT * FROM job_history WHERE session_id=? ORDER BY triggered_at DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM job_history ORDER BY triggered_at DESC LIMIT ?", (limit,)
        ).fetchall()
    db.close()
    return [dict(r) for r in rows]


# ── Dashboard Stats ────────────────────────────────────────────────────────────

@app.get("/dashboard/stats")
def dashboard_stats():
    db = get_db()
    total   = db.execute("SELECT COUNT(*) as c FROM wc_reports").fetchone()["c"]
    active  = db.execute("SELECT COUNT(*) as c FROM wc_reports WHERE status='Active'").fetchone()["c"]
    by_entity = [dict(r) for r in db.execute(
        "SELECT entity, COUNT(*) as count, SUM(CASE WHEN status='Active' THEN 1 ELSE 0 END) as active_count "
        "FROM wc_reports GROUP BY entity ORDER BY entity"
    ).fetchall()]
    jobs_today = db.execute(
        "SELECT COUNT(*) as c FROM job_history WHERE date(triggered_at)=date('now')"
    ).fetchone()["c"]
    total_jobs = db.execute("SELECT COUNT(*) as c FROM job_history").fetchone()["c"]
    db.close()
    return {
        "total_reports": total,
        "active": active,
        "inactive": total - active,
        "by_entity": by_entity,
        "jobs_today": jobs_today,
        "total_jobs": total_jobs,
    }


@app.get("/")
def root():
    return {
        "status": "WC Billing Operations – Agentic AI API v2.0",
        "sk_available": agent._sk_available,
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
