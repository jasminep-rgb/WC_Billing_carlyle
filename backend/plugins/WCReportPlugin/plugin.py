"""
WCReportPlugin  –  Semantic Kernel Native Plugin
=================================================
Each method decorated with @kernel_function is a TOOL the SK agent
can call autonomously when it decides the tool is needed.

The agent receives the user message, reads the tool descriptions,
and decides on its own which function to call and with what arguments.
This is the core of the Agentic / Semantic Kernel pattern.
"""

import json
from typing import Annotated
from semantic_kernel.functions import kernel_function
from database import get_db


class WCReportPlugin:
    """
    Plugin that gives the AI agent access to WC report data in SQLite.
    The agent calls these functions like API tools — it reads the docstring
    to understand what each function does and when to use it.
    """

    @kernel_function(
        name="search_reports",
        description=(
            "Search WC unbilled report configurations by entity and/or fund family. "
            "Entity must be one of: GPE, GCP, ME. "
            "Fund family examples: 'Asia Buyout', 'Japan Buyout', 'Europe Buyout', "
            "'GCP Aviation', 'Direct Lending', 'Infrastructure Credit', 'US Real Estate'. "
            "Use this when user asks to generate, run, or look up a WC report. "
            "Pass empty string '' to get ALL reports for an entity."
        ),
    )
    def search_reports(
        self,
        entity: Annotated[str, "Entity code: GPE, GCP, or ME. Pass empty string for all entities."],
        fund_family: Annotated[str, "Fund family name or keyword. Pass empty string to get all for the entity."],
    ) -> str:
        db = get_db()
        query = "SELECT * FROM wc_reports WHERE 1=1"
        params = []

        if entity.strip():
            query += " AND UPPER(entity) = UPPER(?)"
            params.append(entity.strip())

        if fund_family.strip():
            # Split keywords and search broadly
            keywords = fund_family.strip().lower().split()
            for kw in keywords:
                if len(kw) > 2:
                    query += " AND LOWER(fund_family) LIKE ?"
                    params.append(f"%{kw}%")

        query += " ORDER BY entity, fund_family, unique_id"
        rows = db.execute(query, params).fetchall()
        db.close()

        if not rows:
            return json.dumps({
                "found": False,
                "count": 0,
                "message": f"No report configurations found for entity='{entity}' fund_family='{fund_family}'. "
                           "Please check the entity (GPE/GCP/ME) and fund family name.",
                "reports": []
            })

        reports = []
        for r in rows:
            reports.append({
                "entity": r["entity"],
                "fund_family": r["fund_family"],
                "unique_id": r["unique_id"],
                "file_name": r["file_name"],
                "frequency": r["frequency"],
                "status": r["status"],
                "dist_list_ops": r["dist_list_ops"],
                "dist_list_fcr": r["dist_list_fcr"],
                "gl_bu": r["gl_bu"],
                "pcbu": r["pcbu"],
            })

        return json.dumps({
            "found": True,
            "count": len(reports),
            "reports": reports
        })

    @kernel_function(
        name="list_all_fund_families",
        description=(
            "List all available fund families for a given entity (GPE, GCP, or ME). "
            "Use this when user asks what fund families exist, or asks to show all reports "
            "for an entity like 'list all ME reports' or 'show GPE fund families'."
        ),
    )
    def list_all_fund_families(
        self,
        entity: Annotated[str, "Entity code: GPE, GCP, or ME. Pass empty string for all entities."],
    ) -> str:
        db = get_db()
        if entity.strip():
            rows = db.execute(
                "SELECT DISTINCT fund_family, entity, COUNT(*) as report_count "
                "FROM wc_reports WHERE UPPER(entity)=UPPER(?) "
                "GROUP BY fund_family ORDER BY fund_family",
                (entity.strip(),)
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT DISTINCT fund_family, entity, COUNT(*) as report_count "
                "FROM wc_reports GROUP BY entity, fund_family ORDER BY entity, fund_family"
            ).fetchall()
        db.close()

        result = [{"entity": r["entity"], "fund_family": r["fund_family"], "report_count": r["report_count"]} for r in rows]
        return json.dumps({"entity": entity or "ALL", "fund_families": result, "total": len(result)})

    @kernel_function(
        name="get_report_detail",
        description=(
            "Get full details of a specific WC report by its unique_id. "
            "Use this when user asks about a specific report like GPE_Japan or GCP_Aviation."
        ),
    )
    def get_report_detail(
        self,
        unique_id: Annotated[str, "The unique_id of the report e.g. GPE_Japan, GCP_Aviation, ME_AlpInvest"],
    ) -> str:
        db = get_db()
        row = db.execute(
            "SELECT * FROM wc_reports WHERE LOWER(unique_id) LIKE LOWER(?)",
            (f"%{unique_id.strip()}%",)
        ).fetchone()
        db.close()

        if not row:
            return json.dumps({"found": False, "message": f"Report '{unique_id}' not found."})

        return json.dumps({"found": True, "report": dict(row)})

    @kernel_function(
        name="validate_entity",
        description=(
            "Validate whether an entity name or code is valid. "
            "Valid entities are GPE, GCP, ME. "
            "Use this before triggering any report to confirm the entity exists."
        ),
    )
    def validate_entity(
        self,
        entity: Annotated[str, "Entity name or code to validate"],
    ) -> str:
        db = get_db()
        row = db.execute(
            "SELECT COUNT(*) as c FROM wc_reports WHERE UPPER(entity)=UPPER(?)",
            (entity.strip(),)
        ).fetchone()
        db.close()
        valid = row["c"] > 0
        return json.dumps({
            "valid": valid,
            "entity": entity,
            "message": f"Entity '{entity}' is {'valid' if valid else 'invalid'}. Valid entities: GPE, GCP, ME"
        })
