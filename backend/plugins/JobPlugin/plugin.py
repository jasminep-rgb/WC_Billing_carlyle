"""
JobPlugin  –  Semantic Kernel Native Plugin
============================================
Tools for triggering WC report jobs (simulates RPA bot trigger)
and querying job execution history.
"""

import json
from datetime import datetime
from typing import Annotated
from semantic_kernel.functions import kernel_function
from database import get_db


class JobPlugin:
    """
    Plugin that lets the AI agent trigger WC report generation jobs
    and query job execution history.
    """

    @kernel_function(
        name="trigger_report_job",
        description=(
            "Trigger the RPA bot to generate a WC unbilled report. "
            "Call this ONLY after the user has confirmed they want to proceed. "
            "Requires entity, fund_family, and period (e.g. 'April 2025'). "
            "Returns a job confirmation with file path and distribution list."
        ),
    )
    def trigger_report_job(
        self,
        entity: Annotated[str, "Entity code: GPE, GCP, or ME"],
        fund_family: Annotated[str, "Fund family name exactly as stored in the database"],
        period: Annotated[str, "Reporting period e.g. 'April 2025' or 'March 2025'"],
        session_id: Annotated[str, "Current chat session ID"],
    ) -> str:
        db = get_db()

        # Find matching report configs
        rows = db.execute(
            "SELECT * FROM wc_reports WHERE UPPER(entity)=UPPER(?) AND LOWER(fund_family) LIKE LOWER(?)",
            (entity.strip(), f"%{fund_family.strip()}%")
        ).fetchall()

        if not rows:
            db.close()
            return json.dumps({
                "success": False,
                "message": f"No report configuration found for entity={entity}, fund_family={fund_family}. "
                           "Please verify the entity and fund family name."
            })

        now = datetime.utcnow().isoformat()
        date_str = datetime.utcnow().strftime("%m-%d-%Y")
        triggered = []

        for r in rows:
            file_name = r["file_name"].replace("<MM-DD-YYYY>", date_str)
            file_path = f"/shared/wc_reports/{entity}/{period.replace(' ', '_')}/{file_name}"

            db.execute(
                """INSERT INTO job_history
                   (session_id, entity, fund_family, unique_id, period, status,
                    triggered_at, file_path, message)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (session_id, entity, r["fund_family"], r["unique_id"], period,
                 "Triggered", now, file_path,
                 f"WC Report triggered for {r['fund_family']} – {period}")
            )
            triggered.append({
                "unique_id": r["unique_id"],
                "fund_family": r["fund_family"],
                "file_name": file_name,
                "file_path": file_path,
                "distribution": r["dist_list_ops"],
                "status": "Triggered",
                "period": period,
            })

        db.commit()
        db.close()

        return json.dumps({
            "success": True,
            "triggered_count": len(triggered),
            "entity": entity,
            "fund_family": fund_family,
            "period": period,
            "jobs": triggered,
            "message": f"Successfully triggered {len(triggered)} WC report(s) for {fund_family} ({entity}) for period {period}."
        })

    @kernel_function(
        name="get_job_history",
        description=(
            "Retrieve recent WC report job execution history for the current session. "
            "Use when user asks about job status, recent runs, or execution history."
        ),
    )
    def get_job_history(
        self,
        session_id: Annotated[str, "Current chat session ID"],
        limit: Annotated[str, "Max number of records to return, default 20"] = "20",
    ) -> str:
        db = get_db()
        rows = db.execute(
            "SELECT * FROM job_history WHERE session_id=? ORDER BY triggered_at DESC LIMIT ?",
            (session_id, int(limit))
        ).fetchall()
        db.close()

        jobs = [dict(r) for r in rows]
        return json.dumps({
            "count": len(jobs),
            "jobs": jobs,
            "message": f"Found {len(jobs)} job(s) in history." if jobs else "No jobs triggered in this session yet."
        })

    @kernel_function(
        name="check_existing_report",
        description=(
            "Check if a WC report was already generated for a given entity, fund family, and period. "
            "Use this to detect duplicate generation and warn the user."
        ),
    )
    def check_existing_report(
        self,
        entity: Annotated[str, "Entity code: GPE, GCP, or ME"],
        fund_family: Annotated[str, "Fund family name"],
        period: Annotated[str, "Reporting period e.g. April 2025"],
    ) -> str:
        db = get_db()
        rows = db.execute(
            "SELECT * FROM job_history WHERE UPPER(entity)=UPPER(?) AND LOWER(fund_family) LIKE LOWER(?) AND period=? ORDER BY triggered_at DESC LIMIT 5",
            (entity, f"%{fund_family}%", period)
        ).fetchall()
        db.close()

        if rows:
            existing = [dict(r) for r in rows]
            return json.dumps({
                "exists": True,
                "count": len(existing),
                "previous_runs": existing,
                "message": f"Report for {fund_family} ({entity}) for {period} was already generated on {existing[0]['triggered_at'][:10]}."
            })
        return json.dumps({
            "exists": False,
            "message": f"No previous report found for {fund_family} ({entity}) for {period}. Safe to generate."
        })
