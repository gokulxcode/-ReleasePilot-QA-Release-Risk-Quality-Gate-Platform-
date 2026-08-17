import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.models import TraceLog, TestCase, TestResult, Defect
from backend.app.middleware.chaos import ACTIVE_CHAOS

router = APIRouter(prefix="/rca", tags=["ReleasePilot Root Cause Analysis Engine"])

class TraceStep(BaseModel):
    layer: str # BROWSER, API_GATEWAY, BACKEND_LOGIC, DATABASE, NETWORK
    timestamp: str
    component: str
    status: str # SUCCESS, FAILURE, WARNING, INFO
    detail: str
    payload_snippet: Optional[str]

class RcaReportResponse(BaseModel):
    request_id: str
    scenario_title: str
    affected_module: str
    failure_category: str # SECURITY, PERFORMANCE, DATABASE, CONTRACT, BUSINESS_LOGIC, NETWORK
    confidence_score: int # e.g. 94%
    likely_root_cause: str
    deterministic_evidence: str
    suggested_fix: str
    ai_insights: Optional[str]
    timeline_trace: List[TraceStep]

PRECONFIGURED_RCA = {
    "auth_leak": {
        "scenario_title": "Employee Unauthorized Access to Admin Directory",
        "affected_module": "RBAC / SECURITY",
        "failure_category": "AUTHORIZATION_REGRESSION",
        "confidence_score": 96,
        "likely_root_cause": "Role verification decorator was bypassed in commit 8f9b2d for /api/admin/users. The route handler returned HTTP 200 without validating if token.role == 'ADMIN'.",
        "deterministic_evidence": "Incoming JWT payload {'role': 'EMPLOYEE', 'user_id': 3} -> Route /api/admin/users -> Expected HTTP 403 Forbidden, Actual HTTP 200 OK with full user list serialized.",
        "suggested_fix": "Add '@require_roles(['ADMIN'])' dependency to router handler in backend/app/routers/workhub/admin.py:line 28.",
        "timeline_trace": [
            {"layer": "BROWSER", "timestamp": "10:32:01.104", "component": "WorkHub Web Client", "status": "INFO", "detail": "User 'employee@workhub.com' clicked on Admin panel tab", "payload_snippet": "GET /api/admin/users"},
            {"layer": "API_GATEWAY", "timestamp": "10:32:01.108", "component": "Correlation Middleware", "status": "INFO", "detail": "Assigned Correlation ID REQ-2026-000182, verified Bearer JWT signature", "payload_snippet": "X-Request-ID: REQ-2026-000182"},
            {"layer": "BACKEND_LOGIC", "timestamp": "10:32:01.112", "component": "AdminRouter.get_all_users", "status": "FAILURE", "detail": "RBAC check skipped due to missing role guard decorator", "payload_snippet": "Role 'EMPLOYEE' allowed passage"},
            {"layer": "DATABASE", "timestamp": "10:32:01.116", "component": "SQLite / MySQL Engine", "status": "SUCCESS", "detail": "Executed 'SELECT id, email, full_name, role FROM users' (returned 3 rows)", "payload_snippet": "Rows: 3"},
            {"layer": "API_GATEWAY", "timestamp": "10:32:01.120", "component": "HTTP Response Pipeline", "status": "WARNING", "detail": "Emitted HTTP 200 OK containing restricted user records", "payload_snippet": "Status 200 OK (35ms)"}
        ]
    },
    "search_latency": {
        "scenario_title": "Enterprise Search Query SLA Violation",
        "affected_module": "SEARCH / PERFORMANCE",
        "failure_category": "PERFORMANCE_REGRESSION",
        "confidence_score": 92,
        "likely_root_cause": "Missing composite database index on tasks(title, description) combined with unindexed wildcard ILIKE query scanning full table space.",
        "deterministic_evidence": "GET /api/search?q=deployment baseline 280ms vs current 5020ms. SLA threshold is 500ms (+1566% regression).",
        "suggested_fix": "Create composite index 'idx_tasks_search_lookup' on columns (title, description) or implement inverted full-text search index.",
        "timeline_trace": [
            {"layer": "BROWSER", "timestamp": "10:33:14.200", "component": "WorkHub Search Bar", "status": "INFO", "detail": "Client initiated search query for 'deployment'", "payload_snippet": "GET /api/search?q=deployment"},
            {"layer": "API_GATEWAY", "timestamp": "10:33:14.204", "component": "FastAPI Router", "status": "INFO", "detail": "Dispatched query to SearchService", "payload_snippet": "X-Request-ID: REQ-2026-000183"},
            {"layer": "BACKEND_LOGIC", "timestamp": "10:33:14.210", "component": "SearchEngine.search_all", "status": "WARNING", "detail": "Sequential full-table scan dispatched across 4 entity tables", "payload_snippet": "Tables: projects, tasks, comments, users"},
            {"layer": "DATABASE", "timestamp": "10:33:19.180", "component": "Database Storage Engine", "status": "FAILURE", "detail": "Full table scan latency: 4960ms (No index utilized for wildcard match)", "payload_snippet": "Execution Time: 4960ms"},
            {"layer": "API_GATEWAY", "timestamp": "10:33:19.220", "component": "HTTP Response Pipeline", "status": "FAILURE", "detail": "Emitted HTTP 200 OK after 5020ms (SLA Breach)", "payload_snippet": "Duration: 5020ms"}
        ]
    },
    "contract_mismatch": {
        "scenario_title": "Executive Dashboard API Schema Contract Violation",
        "affected_module": "DASHBOARD / API CONTRACT",
        "failure_category": "API_CONTRACT_REGRESSION",
        "confidence_score": 98,
        "likely_root_cause": "Backend field renaming in Pydantic schema model: 'userId' was replaced with 'id' without updating OpenAPI consumer contract.",
        "deterministic_evidence": "Consumer expected schema requires mandatory integer 'userId'. Received payload containing 'id' and missing 'userId'.",
        "suggested_fix": "Add alias or backwards-compatible field mapping in DashboardSummaryResponse: 'userId: int = Field(alias='id')'.",
        "timeline_trace": [
            {"layer": "BROWSER", "timestamp": "10:34:02.050", "component": "WorkHub Dashboard KPI", "status": "INFO", "detail": "Dashboard mounted, requesting user KPI summary", "payload_snippet": "GET /api/dashboard/summary"},
            {"layer": "API_GATEWAY", "timestamp": "10:34:02.055", "component": "Contract Validator Interceptor", "status": "WARNING", "detail": "Schema validation comparator executed against JSON spec v2.3", "payload_snippet": "Contract Spec: v2.3"},
            {"layer": "BACKEND_LOGIC", "timestamp": "10:34:02.062", "component": "DashboardRouter.get_summary", "status": "FAILURE", "detail": "Serialized response with modified key 'id' instead of 'userId'", "payload_snippet": "{'id': 1, 'user_name': 'Admin', ...}"},
            {"layer": "API_GATEWAY", "timestamp": "10:34:02.070", "component": "ReleasePilot Contract Sentinel", "status": "FAILURE", "detail": "CONTRACT REGRESSION: Missing required field 'userId'", "payload_snippet": "Severity: HIGH"}
        ]
    },
    "cart_mismatch": {
        "scenario_title": "E-Commerce / Cart Total Arithmetic Calculation Defect",
        "affected_module": "CART / BUSINESS LOGIC",
        "failure_category": "BUSINESS_LOGIC_CALCULATION_MISMATCH",
        "confidence_score": 95,
        "likely_root_cause": "Stale surcharge calculation rule in backend service added a legacy ₹100 fee to total without displaying line-item in breakdown.",
        "deterministic_evidence": "Line items: Product A (₹100) + Product B (₹200) + Product C (₹300) = Expected ₹600. Backend calculated total = ₹700.",
        "suggested_fix": "Remove deprecated legacy surcharge fee accumulator in backend/app/routers/workhub/payments.py:line 54.",
        "timeline_trace": [
            {"layer": "BROWSER", "timestamp": "10:35:10.010", "component": "WorkHub Checkout View", "status": "INFO", "detail": "Items in cart: Product A (₹100), Product B (₹200), Product C (₹300)", "payload_snippet": "Items: 3, Client expected total: 600"},
            {"layer": "API_GATEWAY", "timestamp": "10:35:10.015", "component": "FastAPI Payments Router", "status": "INFO", "detail": "POST /api/payments/calculate-cart received", "payload_snippet": "X-Request-ID: REQ-2026-000185"},
            {"layer": "BACKEND_LOGIC", "timestamp": "10:35:10.022", "component": "CartCalculator.compute", "status": "FAILURE", "detail": "Computed sum of items (₹600) and incorrectly appended hidden fee (+₹100)", "payload_snippet": "Calculated Total: 700.0"},
            {"layer": "BROWSER", "timestamp": "10:35:10.035", "component": "QA Assert Validation", "status": "FAILURE", "detail": "Assertion Failed: expected 600.0 == actual 700.0", "payload_snippet": "Mismatch: +₹100"}
        ]
    }
}

@router.get("/analyze/{scenario_key}", response_model=RcaReportResponse)
def analyze_root_cause(scenario_key: str, request_id: Optional[str] = None):
    key = scenario_key.lower()
    if key not in PRECONFIGURED_RCA:
        key = "auth_leak"

    data = PRECONFIGURED_RCA[key]
    req_id = request_id or f"REQ-2026-{182 if key == 'auth_leak' else 183}"

    # --- Gemini AI Root Cause Insights ---
    ai_insight = None
    if settings.GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-3.7-flash")
            prompt = f"""You are a senior QA engineering expert specializing in root cause analysis.

A critical production failure has been detected with the following details:
- Scenario: {data['scenario_title']}
- Failure Category: {data['failure_category']}
- Affected Module: {data['affected_module']}
- Root Cause Evidence: {data['likely_root_cause']}
- Deterministic Evidence: {data['deterministic_evidence']}

Write a concise 2–3 sentence expert-level engineering insight explaining:
1. Why this failure pattern is particularly dangerous for production systems.
2. What monitoring or guardrail change would prevent this from recurring.

Be specific to the failure described. Output only the insight text, no bullet points or headers."""

            ai_res = model.generate_content(prompt)
            ai_insight = f"🤖 AI Engineering Insight: {ai_res.text.strip()}"
        except Exception as e:
            # Graceful deterministic fallback
            ai_insight = (
                f"AI Insight (Deterministic Fallback): The failure in {data['affected_module']} "
                f"follows a well-known class of {data['failure_category']} regressions. "
                f"Recommend adding automated regression coverage and policy enforcement in CI/CD gate."
            )
    else:
        ai_insight = (
            f"AI Insight (Deterministic Fallback): The failure in {data['affected_module']} "
            f"follows a well-known class of {data['failure_category']} regressions. "
            f"Recommend adding automated regression coverage and policy enforcement in CI/CD gate."
        )

    steps = [TraceStep(**s) for s in data["timeline_trace"]]

    return RcaReportResponse(
        request_id=req_id,
        scenario_title=data["scenario_title"],
        affected_module=data["affected_module"],
        failure_category=data["failure_category"],
        confidence_score=data["confidence_score"],
        likely_root_cause=data["likely_root_cause"],
        deterministic_evidence=data["deterministic_evidence"],
        suggested_fix=data["suggested_fix"],
        ai_insights=ai_insight,
        timeline_trace=steps
    )
