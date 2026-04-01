"""
sk_agent.py  –  Microsoft Semantic Kernel Agentic Orchestrator
===============================================================

ARCHITECTURE:
─────────────
User Message
    │
    ▼
SemanticKernelAgent.process_message()
    │
    ├─► Build Kernel  (Azure OpenAI GPT-4o as the LLM brain)
    │
    ├─► Register Plugins (tools the agent can call)
    │     ├── WCReportPlugin   → search_reports, list_all_fund_families,
    │     │                       get_report_detail, validate_entity
    │     ├── JobPlugin        → trigger_report_job, get_job_history,
    │     │                       check_existing_report
    │     └── ValidationPlugin → validate_report_request, get_entity_summary
    │
    ├─► ChatCompletionAgent with FunctionChoiceBehavior.Auto()
    │     │   The agent sees all tools and AUTONOMOUSLY decides:
    │     │   • Which tools to call
    │     │   • What arguments to pass
    │     │   • Whether to chain multiple tool calls
    │     │   This is the "agentic" behavior — no if/else routing.
    │     ▼
    │   Azure OpenAI GPT-4o
    │     │
    │     ├── Calls tool: search_reports(entity="GPE", fund_family="Japan Buyout")
    │     │     └─ Returns exact DB rows for Japan Buyout
    │     │
    │     ├── Calls tool: validate_report_request(...)
    │     │     └─ Returns validation result
    │     │
    │     └── Synthesizes final natural language response
    │
    └─► Return structured JSON with response + action + data
         │
         ▼
    FastAPI /chat endpoint → React frontend
"""

import os, json, re
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

AZURE_KEY        = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_ENDPOINT   = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
AZURE_API_VERSION= os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview")

# ── System prompt for the SK agent ────────────────────────────────────────────
SYSTEM_PROMPT = """You are an Agentic AI assistant for Carlyle's Working Capital Billing Operations.
You help business users generate WC unbilled reports, validate configurations, and track job status.

AVAILABLE ENTITIES: GPE, GCP, ME

YOUR WORKFLOW for report generation requests:
1. Use search_reports() to find matching configurations
2. Use validate_report_request() to validate the request
3. If multiple configs exist, list them and ask the user which to proceed with
4. Check for existing reports with check_existing_report()
5. Only call trigger_report_job() after explicit user confirmation ("yes", "proceed", "confirm")
6. Return a clear summary with file paths and distribution lists

IMPORTANT RULES:
- NEVER assume "Asia Buyout" when user says "Japan Buyout" — they are different fund families
- Always call the database tools to look up EXACT matches
- If entity is unclear, ask the user: GPE, GCP, or ME?
- For "list all ME reports" — call list_all_fund_families(entity="ME")
- For "run WC for Japan Buyout" — call search_reports(entity="GPE", fund_family="Japan Buyout")
- Always confirm before triggering any report

RESPONSE FORMAT:
Always return a JSON object (no markdown fences):
{
  "response": "Natural language message for the user. Use **bold** for key terms.",
  "action": "one of: show_reports | show_families | trigger_confirm | triggered | show_jobs | general | error",
  "entity": "GPE or GCP or ME or null",
  "fund_family": "exact fund family name or null",
  "period": "e.g. April 2025 or null",
  "data": { ...structured data from tool calls... }
}
"""

# ── Fallback rule-based engine (used when SK/Azure not available) ─────────────
class FallbackEngine:
    """
    Pure Python rule-based engine. Used when Azure OpenAI is not configured.
    Performs EXACT keyword matching against the SQLite database.
    This is what was broken before — it only matched 'Asia Buyout'.
    Now it properly searches fund_family using DB queries.
    """

    def process(self, message: str, session_id: str) -> dict:
        from database import get_db
        msg = message.lower().strip()

        # ── Detect entity ──────────────────────────────────────────────────────
        entity = None
        if any(x in msg for x in ["gpe", "global private equity"]):
            entity = "GPE"
        elif any(x in msg for x in ["gcp", "global credit"]):
            entity = "GCP"
        elif msg.startswith("me ") or " me " in msg or msg == "me" or "middle east" in msg or "me reports" in msg:
            entity = "ME"

        # ── Detect intent ──────────────────────────────────────────────────────
        is_generate = any(x in msg for x in ["generate", "run", "create", "trigger", "unbilled wc", "wc report", "unbilled"])
        is_list     = any(x in msg for x in ["list", "show", "all reports", "all fund", "what fund", "available"])
        is_history  = any(x in msg for x in ["history", "status", "jobs", "triggered", "recent"])

        db = get_db()

        # ── List all fund families for entity ──────────────────────────────────
        if is_list and entity:
            rows = db.execute(
                "SELECT DISTINCT fund_family, COUNT(*) as cnt FROM wc_reports "
                "WHERE UPPER(entity)=? GROUP BY fund_family ORDER BY fund_family",
                (entity,)
            ).fetchall()
            db.close()
            families = [{"fund_family": r["fund_family"], "count": r["cnt"]} for r in rows]
            return {
                "response": f"Here are all fund families configured under **{entity}** ({len(families)} total):",
                "action": "show_families",
                "entity": entity,
                "fund_family": None,
                "period": None,
                "data": {"fund_families": families, "entity": entity}
            }

        # ── Search fund family by keyword in DB ────────────────────────────────
        fund_family = None
        matched_reports = []
        if is_generate or is_list:
            # Build a keyword list from the message, excluding stopwords
            stopwords = {"generate", "run", "create", "wc", "report", "reports", "for",
                         "unbilled", "the", "a", "an", "show", "list", "all", "me",
                         "gpe", "gcp", "please", "can", "you", "i", "want"}
            keywords = [w for w in re.sub(r"[^a-z0-9 ]", " ", msg).split()
                        if w not in stopwords and len(w) > 2]

            # Search DB by each keyword
            for kw in keywords:
                q = "SELECT * FROM wc_reports WHERE LOWER(fund_family) LIKE ?"
                params = [f"%{kw}%"]
                if entity:
                    q += " AND UPPER(entity)=?"
                    params.append(entity)
                rows = db.execute(q, params).fetchall()
                if rows:
                    fund_family = rows[0]["fund_family"]
                    if not entity:
                        entity = rows[0]["entity"]
                    matched_reports = [dict(r) for r in rows]
                    break

        # ── Job history ────────────────────────────────────────────────────────
        if is_history:
            rows = db.execute(
                "SELECT * FROM job_history WHERE session_id=? ORDER BY triggered_at DESC LIMIT 15",
                (session_id,)
            ).fetchall()
            db.close()
            jobs = [dict(r) for r in rows]
            return {
                "response": f"Here are your recent job runs ({len(jobs)} found)." if jobs else "No jobs triggered yet in this session.",
                "action": "show_jobs",
                "entity": None, "fund_family": None, "period": None,
                "data": {"jobs": jobs}
            }

        db.close()

        # ── Found fund family – confirm with user ──────────────────────────────
        if fund_family and matched_reports:
            period = datetime.utcnow().strftime("%B %Y")
            # Extract period from message if present
            months = ["january","february","march","april","may","june",
                      "july","august","september","october","november","december"]
            for month in months:
                if month in msg:
                    year = re.search(r"20\d{2}", msg)
                    period = month.capitalize() + " " + (year.group() if year else str(datetime.utcnow().year))
                    break

            return {
                "response": f"I found **{len(matched_reports)}** report configuration(s) for **{fund_family}** ({entity}). Do you want to proceed and generate the WC report for **{period}**?",
                "action": "trigger_confirm",
                "entity": entity,
                "fund_family": fund_family,
                "period": period,
                "data": {"reports": matched_reports, "entity": entity, "fund_family": fund_family, "period": period}
            }

        # ── Entity found but no fund family ───────────────────────────────────
        if entity and not fund_family and (is_generate or is_list):
            from database import get_db as gdb
            db2 = gdb()
            rows = db2.execute(
                "SELECT DISTINCT fund_family FROM wc_reports WHERE UPPER(entity)=? ORDER BY fund_family",
                (entity,)
            ).fetchall()
            db2.close()
            families = [r["fund_family"] for r in rows if r["fund_family"]]
            return {
                "response": f"Which fund family would you like to generate a WC report for under **{entity}**? Available fund families:",
                "action": "show_families",
                "entity": entity, "fund_family": None, "period": None,
                "data": {"fund_families": [{"fund_family": f} for f in families], "entity": entity}
            }

        # ── Default greeting ───────────────────────────────────────────────────
        return {
            "response": "Hello! I'm your **Working Capital Billing Operations** AI assistant.\n\nI can help you:\n• Generate WC unbilled reports for GPE, GCP, or ME\n• Look up report configurations and schedules\n• Track job execution history\n• Validate report parameters\n\nTry: *\"Generate WC report for Japan Buyout\"* or *\"List all GCP fund families\"*",
            "action": "general",
            "entity": None, "fund_family": None, "period": None,
            "data": None
        }


# ── Semantic Kernel Agent ──────────────────────────────────────────────────────
class SemanticKernelAgent:
    """
    The main agentic AI orchestrator using Microsoft Semantic Kernel 1.x.

    HOW IT WORKS:
    1. Creates a Semantic Kernel with Azure OpenAI as the AI service
    2. Registers 3 plugins (WCReportPlugin, JobPlugin, ValidationPlugin)
       Each plugin exposes @kernel_function tools the AI can call
    3. Creates a ChatCompletionAgent with FunctionChoiceBehavior.Auto()
       This means the AI AUTONOMOUSLY decides which tools to call
    4. The agent handles multi-turn conversations via AgentGroupChat
    5. Falls back to FallbackEngine if Azure credentials are missing
    """

    def __init__(self):
        self._sk_available = self._check_sk()
        self.fallback = FallbackEngine()

    def _check_sk(self) -> bool:
        try:
            import semantic_kernel  # noqa
            return bool(AZURE_KEY and AZURE_ENDPOINT)
        except ImportError:
            return False

    async def _build_kernel(self):
        """
        Build a Semantic Kernel instance with:
        - Azure OpenAI Chat Completion service (GPT-4o)
        - All 3 plugins registered
        - Auto function calling enabled
        """
        from semantic_kernel import Kernel
        from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
        from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
        from semantic_kernel.connectors.ai.open_ai.prompt_execution_settings.azure_chat_prompt_execution_settings import (
            AzureChatPromptExecutionSettings,
        )

        # Import our plugins
        import sys, os
        sys.path.insert(0, os.path.dirname(__file__))
        from plugins.WCReportPlugin.plugin import WCReportPlugin
        from plugins.JobPlugin.plugin import JobPlugin
        from plugins.ValidationPlugin.plugin import ValidationPlugin

        kernel = Kernel()

        # Register Azure OpenAI as the AI brain
        kernel.add_service(
            AzureChatCompletion(
                service_id="azure-gpt4o",
                deployment_name=AZURE_DEPLOYMENT,
                endpoint=AZURE_ENDPOINT,
                api_key=AZURE_KEY,
                api_version=AZURE_API_VERSION,
            )
        )

        # Register all 3 plugins — these become tools the AI can call
        kernel.add_plugin(WCReportPlugin(),   plugin_name="WCReportPlugin")
        kernel.add_plugin(JobPlugin(),        plugin_name="JobPlugin")
        kernel.add_plugin(ValidationPlugin(), plugin_name="ValidationPlugin")

        # Enable auto function calling — agent decides when to call tools
        exec_settings = AzureChatPromptExecutionSettings(
            service_id="azure-gpt4o",
            function_choice_behavior=FunctionChoiceBehavior.Auto(),
            max_tokens=2000,
            temperature=0.1,
        )

        return kernel, exec_settings

    async def process_message(self, message: str, session_id: str, history: list) -> dict:
        """
        Main entry point called by FastAPI /chat endpoint.
        1. Try Semantic Kernel with Azure OpenAI
        2. Fall back to rule-based engine if SK not available
        """

        if not self._sk_available:
            return self.fallback.process(message, session_id)

        try:
            from semantic_kernel.agents import ChatCompletionAgent
            from semantic_kernel.contents import ChatHistory

            kernel, exec_settings = await self._build_kernel()

            # Create the ChatCompletionAgent — this is the SK Agentic AI
            agent = ChatCompletionAgent(
                kernel=kernel,
                name="WCBillingAgent",
                instructions=SYSTEM_PROMPT,
                execution_settings=exec_settings,
            )

            # Build chat history for multi-turn context
            chat = ChatHistory()
            # Add past conversation (last 10 turns)
            for h in history[-10:]:
                if h.get("role") == "user":
                    chat.add_user_message(h["content"])
                elif h.get("role") == "assistant":
                    chat.add_assistant_message(h["content"])

            # Add current session_id context so JobPlugin knows which session
            enriched_message = f"[session_id: {session_id}]\n{message}"
            chat.add_user_message(enriched_message)

            # Run the agent — it will autonomously call tools as needed
            full_response = ""
            async for msg in agent.invoke(chat):
                if msg.content:
                    full_response += str(msg.content)

            # Parse the JSON the agent returns
            raw = full_response.strip()
            raw = re.sub(r"^```json\s*|^```\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                # Agent returned plain text instead of JSON — wrap it
                parsed = {
                    "response": raw,
                    "action": "general",
                    "entity": None, "fund_family": None, "period": None,
                    "data": None
                }

            return parsed

        except Exception as e:
            # If SK fails for any reason, fall back to rule-based
            print(f"[SK Agent Error] {e} — using fallback")
            return self.fallback.process(message, session_id)

    async def confirm_and_trigger(self, entity: str, fund_family: str, period: str, session_id: str) -> dict:
        """
        Called when user clicks the 'Yes, Proceed' confirm button in the frontend.
        Directly triggers the job via JobPlugin without going through the LLM.
        """
        from plugins.JobPlugin.plugin import JobPlugin
        plugin = JobPlugin()
        result_json = plugin.trigger_report_job(
            entity=entity,
            fund_family=fund_family,
            period=period,
            session_id=session_id,
        )
        result = json.loads(result_json)

        if result["success"]:
            jobs = result.get("jobs", [])
            response_lines = [
                f"✅ Successfully triggered **{result['triggered_count']}** WC report(s) for **{fund_family}** ({entity}) — **{period}**\n"
            ]
            for j in jobs:
                response_lines.append(f"• **{j['unique_id']}** → `{j['file_name']}`")
                if j.get("distribution"):
                    response_lines.append(f"  📧 Distribution: {j['distribution']}")
            return {
                "response": "\n".join(response_lines),
                "action": "triggered",
                "entity": entity,
                "fund_family": fund_family,
                "period": period,
                "data": result
            }
        else:
            return {
                "response": f"❌ Failed to trigger report: {result.get('message')}",
                "action": "error",
                "entity": entity, "fund_family": fund_family, "period": period,
                "data": result
            }
