import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.models import Release, TestRun, TestResult, Defect, RiskAssessment

router = APIRouter(prefix="/risk", tags=["ReleasePilot Risk Engine"])

def call_gemini(prompt: str) -> Optional[str]:
    """Call Gemini AI with graceful fallback to None on any error."""
    if not settings.GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-3.7-flash")
        res = model.generate_content(prompt)
        return res.text.strip()
    except Exception:
        return None

class RiskAnalysisRequest(BaseModel):
    release_id: int

class RiskFactor(BaseModel):
    name: str
    weight: int
    score_contribution: int
    description: str
    status: str # NORMAL, WARNING, CRITICAL

class RiskAssessmentResponse(BaseModel):
    release_id: int
    release_version: str
    risk_score: int # 0 - 100
    risk_level: str # LOW, MEDIUM, HIGH, CRITICAL
    factors: List[RiskFactor]
    recommendations: List[str]
    gate_decision: str # SHIP, BLOCK, CONDITIONAL
    ai_summary: Optional[str] = None  # Gemini AI executive summary

def calculate_release_risk(release: Release, db: Session) -> dict:
    latest_run = db.query(TestRun).filter(TestRun.release_id == release.id).order_by(TestRun.started_at.desc()).first()
    defects = db.query(Defect).filter(Defect.release_id == release.id).all()
    
    # 1. Changed Components Factor (Max: 20 pts)
    try:
        comps = json.loads(release.changed_components_json) if release.changed_components_json else []
    except Exception:
        comps = []
    
    crit_components = ["AuthMiddleware", "PaymentAPI", "CartService"]
    has_crit_component = any(c in crit_components for c in comps)
    comp_score = min(len(comps) * 5 + (10 if has_crit_component else 0), 20)
    
    # 2. Test Execution & Failure Factor (Max: 35 pts)
    test_score = 0
    failed_count = latest_run.failed if latest_run else 0
    if latest_run and latest_run.total_tests > 0:
        fail_pct = (latest_run.failed / latest_run.total_tests) * 100
        if failed_count > 0:
            test_score = min(int(fail_pct * 3.5) + (failed_count * 3), 35)

    # 3. Security & RBAC Failures (Max: 25 pts)
    security_score = 0
    critical_defects = [d for d in defects if d.severity.upper() == "CRITICAL" and d.status.upper() in ["OPEN", "IN_PROGRESS"]]
    security_defects = [d for d in defects if "security" in d.title.lower() or "authorization" in d.title.lower() or "rbac" in d.title.lower()]
    
    if security_defects or any("AUTH" in (d.module or "").upper() for d in critical_defects):
        security_score = 25
    elif critical_defects:
        security_score = min(len(critical_defects) * 12, 25)

    # 4. Performance & API Contract Regressions (Max: 20 pts)
    regression_score = 0
    perf_defects = [d for d in defects if "performance" in d.title.lower() or "latency" in d.title.lower() or "contract" in d.title.lower()]
    if perf_defects:
        regression_score = min(len(perf_defects) * 10, 20)

    # Total Risk Score (0-100)
    total_score = min(comp_score + test_score + security_score + regression_score, 100)

    # Risk Level
    if total_score <= 30:
        level = "LOW"
    elif total_score <= 60:
        level = "MEDIUM"
    elif total_score <= 80:
        level = "HIGH"
    else:
        level = "CRITICAL"

    # Deterministic Gate Decision:
    # BLOCK if: security_score >= 20 or critical_defects > 0 or total_score >= 81 or failed tests > 5
    if security_score >= 20 or len(critical_defects) > 0 or total_score >= 81 or (latest_run and latest_run.failed >= 5):
        decision = "BLOCK"
    elif total_score <= 30 and (latest_run and latest_run.failed == 0):
        decision = "SHIP"
    else:
        decision = "CONDITIONAL"

    factors = [
        RiskFactor(
            name="Component Surface Change",
            weight=20,
            score_contribution=comp_score,
            description=f"{len(comps)} components modified ({', '.join(comps)})",
            status="CRITICAL" if comp_score > 15 else ("WARNING" if comp_score > 8 else "NORMAL")
        ),
        RiskFactor(
            name="Test Failure Rate",
            weight=35,
            score_contribution=test_score,
            description=f"{failed_count} failed test cases in latest test execution run",
            status="CRITICAL" if test_score > 20 else ("WARNING" if test_score > 5 else "NORMAL")
        ),
        RiskFactor(
            name="Security & RBAC Integrity",
            weight=25,
            score_contribution=security_score,
            description=f"{len(security_defects)} authorization/security defects identified",
            status="CRITICAL" if security_score > 15 else ("WARNING" if security_score > 0 else "NORMAL")
        ),
        RiskFactor(
            name="Contract & Performance Stability",
            weight=20,
            score_contribution=regression_score,
            description=f"{len(perf_defects)} contract or latency regressions detected",
            status="CRITICAL" if regression_score > 15 else ("WARNING" if regression_score > 0 else "NORMAL")
        )
    ]

    recommendations = []
    if decision == "BLOCK":
        recommendations.append("DO NOT DEPLOY: Critical release blockers must be resolved before proceeding.")
        if security_score > 0:
            recommendations.append("Fix RBAC authorization leak on administrative endpoints.")
        if test_score > 15:
            recommendations.append("Rerun failed regression test suites after applying developer patches.")
        if regression_score > 0:
            recommendations.append("Restore breaking API contract schema compatibility.")
    elif decision == "CONDITIONAL":
        recommendations.append("CONDITIONAL SHIP: Review non-critical failures with engineering lead.")
        recommendations.append("Ensure canary deployment is enabled with automated rollback.")
    else:
        recommendations.append("SAFE TO SHIP: All quality gate criteria satisfied with low release risk.")
        recommendations.append("Proceed with standard production deployment pipeline.")

    # --- Gemini AI Executive Summary ---
    ai_summary = None
    factor_summary = "; ".join(
        f"{f.name}: {f.score_contribution}/{f.weight} pts ({f.status})"
        for f in factors
    )
    ai_prompt = f"""You are an expert QA Release Engineer.

Analyze this software release risk assessment and write a 2-sentence executive summary:
- Release: {release.version} ({release.environment})
- Risk Score: {total_score}/100 ({level} risk)
- Gate Decision: {decision}
- Factor Breakdown: {factor_summary}
- Changed Components: {', '.join(comps)}

Be direct and technical. State whether deployment is safe and what the highest priority concern is.
Output only the 2-sentence summary, no headers or bullet points."""
    gemini_text = call_gemini(ai_prompt)
    if gemini_text:
        ai_summary = f"🤖 AI Risk Summary: {gemini_text}"

    return {
        "release_id": release.id,
        "release_version": release.version,
        "risk_score": total_score,
        "risk_level": level,
        "factors": factors,
        "recommendations": recommendations,
        "gate_decision": decision,
        "ai_summary": ai_summary
    }

@router.post("/analyze", response_model=RiskAssessmentResponse)
def analyze_risk(payload: RiskAnalysisRequest, db: Session = Depends(get_db)):
    release = db.query(Release).filter(Release.id == payload.release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    result = calculate_release_risk(release, db)
    
    # Update release record
    release.risk_score = result["risk_score"]
    release.decision = result["gate_decision"]
    db.commit()

    return result

@router.get("/{release_id}", response_model=RiskAssessmentResponse)
def get_risk_assessment(release_id: int, db: Session = Depends(get_db)):
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    return calculate_release_risk(release, db)


class AiExplainRequest(BaseModel):
    topic: str  # e.g. "RBAC leak", "search latency", "contract mismatch"
    context: Optional[str] = None

@router.post("/ai-explain")
def ai_explain_risk(payload: AiExplainRequest):
    """Ask Gemini to explain a QA risk topic in plain English for interview/demo."""
    prompt = f"""You are ReleasePilot, an AI-powered QA release gate assistant.

Explain the following QA risk topic in 3 concise sentences, as if briefing a CTO:
Topic: {payload.topic}
{('Additional context: ' + payload.context) if payload.context else ''}

Cover: what it is, why it matters for production safety, and how to prevent it.
Output only the explanation, no headers or bullet points."""

    result = call_gemini(prompt)
    if result:
        return {"topic": payload.topic, "explanation": result, "source": "GEMINI_AI"}
    return {
        "topic": payload.topic,
        "explanation": f"Risk topic '{payload.topic}' requires careful investigation. Deterministic analysis indicates potential impact on production stability. Recommend immediate regression test coverage and CI gate enforcement.",
        "source": "DETERMINISTIC_FALLBACK"
    }
