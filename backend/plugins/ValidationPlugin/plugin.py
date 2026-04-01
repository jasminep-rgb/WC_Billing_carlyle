"""
ValidationPlugin  –  Semantic Kernel Native Plugin
====================================================
Pre-processing validation layer. The agent calls these tools
BEFORE triggering any report to apply governance rules.
"""

import json
from datetime import datetime
from typing import Annotated
from semantic_kernel.functions import kernel_function
from database import get_db


class ValidationPlugin:
    """
    Plugin that validates user inputs and applies governance rules.
    Called by the agent before triggering any report generation.
    """

    VALID_ENTITIES = {"GPE", "GCP", "ME"}

    @kernel_function(
        name="validate_report_request",
        description=(
            "Validate a complete WC report generation request. "
            "Checks entity validity, fund family existence, and period format. "
            "Always call this before trigger_report_job."
        ),
    )
    def validate_report_request(
        self,
        entity: Annotated[str, "Entity code to validate: GPE, GCP, or ME"],
        fund_family: Annotated[str, "Fund family name to validate"],
        period: Annotated[str, "Reporting period to validate e.g. April 2025"],
    ) -> str:
        errors = []
        warnings = []

        # 1. Validate entity
        if entity.upper() not in self.VALID_ENTITIES:
            errors.append(f"Invalid entity '{entity}'. Must be one of: GPE, GCP, ME.")

        # 2. Validate fund family exists in DB
        db = get_db()
        count = db.execute(
            "SELECT COUNT(*) as c FROM wc_reports WHERE UPPER(entity)=UPPER(?) AND LOWER(fund_family) LIKE LOWER(?)",
            (entity, f"%{fund_family}%")
        ).fetchone()["c"]

        if count == 0:
            # Try fuzzy match
            suggestions = db.execute(
                "SELECT DISTINCT fund_family FROM wc_reports WHERE UPPER(entity)=UPPER(?) LIMIT 10",
                (entity,)
            ).fetchall()
            suggestion_list = [r["fund_family"] for r in suggestions]
            errors.append(
                f"Fund family '{fund_family}' not found in {entity}. "
                f"Available fund families include: {', '.join(suggestion_list[:8])}"
            )
        db.close()

        # 3. Validate period format
        if period:
            try:
                datetime.strptime(period, "%B %Y")
            except ValueError:
                try:
                    datetime.strptime(period, "%b %Y")
                except ValueError:
                    warnings.append(f"Period '{period}' format may be unusual. Expected format: 'April 2025'")

        is_valid = len(errors) == 0
        return json.dumps({
            "valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "entity": entity,
            "fund_family": fund_family,
            "period": period,
            "message": "Validation passed. Safe to trigger report." if is_valid else f"Validation failed: {'; '.join(errors)}"
        })

    @kernel_function(
        name="get_entity_summary",
        description=(
            "Get a summary of what reports are configured for an entity. "
            "Use when user asks general questions about an entity's reports."
        ),
    )
    def get_entity_summary(
        self,
        entity: Annotated[str, "Entity code: GPE, GCP, or ME"],
    ) -> str:
        db = get_db()
        total = db.execute(
            "SELECT COUNT(*) as c FROM wc_reports WHERE UPPER(entity)=UPPER(?)", (entity,)
        ).fetchone()["c"]
        active = db.execute(
            "SELECT COUNT(*) as c FROM wc_reports WHERE UPPER(entity)=UPPER(?) AND status='Active'", (entity,)
        ).fetchone()["c"]
        families = db.execute(
            "SELECT DISTINCT fund_family FROM wc_reports WHERE UPPER(entity)=UPPER(?) ORDER BY fund_family", (entity,)
        ).fetchall()
        db.close()

        family_list = [r["fund_family"] for r in families if r["fund_family"]]
        return json.dumps({
            "entity": entity,
            "total_reports": total,
            "active_reports": active,
            "inactive_reports": total - active,
            "fund_families": family_list,
            "fund_family_count": len(family_list)
        })
