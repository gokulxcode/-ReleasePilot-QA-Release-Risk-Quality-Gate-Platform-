import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Release, TestRun, Defect

router = APIRouter(prefix="/releases", tags=["ReleasePilot Release Management"])

class ReleaseCreate(BaseModel):
    version: str
    release_date: str
    environment: Optional[str] = "STAGING"
    changed_components: List[str]
    commit_summary: Optional[str] = ""

class ImpactNode(BaseModel):
    component: str
    affected_apis: List[str]
    affected_workflows: List[str]
    risk_level: str # HIGH, MEDIUM, LOW
    suggested_test_modules: List[str]

class ReleaseResponse(BaseModel):
    id: int
    version: str
    release_date: str
    environment: str
    changed_components: List[str]
    commit_summary: Optional[str]
    test_status: str
    risk_score: int
    decision: str
    created_at: str

# Component to workflow impact dependency mapping
COMPONENT_IMPACT_MAP = {
    "AuthMiddleware": {
        "affected_apis": ["/api/auth/login", "/api/admin/users", "/api/users/me"],
        "affected_workflows": ["User Authentication", "RBAC Boundary Enforcement", "Session Lifecycle"],
        "risk_level": "CRITICAL",
        "suggested_test_modules": ["AUTH", "RBAC", "SECURITY"]
    },
    "PaymentAPI": {
        "affected_apis": ["/api/payments/checkout", "/api/payments/calculate-cart"],
        "affected_workflows": ["Checkout Flow", "Idempotency Ledger", "Payment Gateway Simulation"],
        "risk_level": "HIGH",
        "suggested_test_modules": ["PAYMENT", "CART", "API"]
    },
    "CartService": {
        "affected_apis": ["/api/payments/calculate-cart", "/api/payments/checkout"],
        "affected_workflows": ["Cart Price Calculation", "Tax / Discount Breakdown", "Order Creation"],
        "risk_level": "HIGH",
        "suggested_test_modules": ["CART", "API"]
    },
    "SearchService": {
        "affected_apis": ["/api/search"],
        "affected_workflows": ["Global Enterprise Search", "Entity Index Lookup", "Query Latency SLA"],
        "risk_level": "HIGH",
        "suggested_test_modules": ["SEARCH", "PERFORMANCE"]
    },
    "ProjectTaskService": {
        "affected_apis": ["/api/projects", "/api/tasks", "/api/tasks/{id}/comments"],
        "affected_workflows": ["Project Management", "Task Kanban Assignment", "Collaboration Comments"],
        "risk_level": "MEDIUM",
        "suggested_test_modules": ["PROJECTS", "TASKS", "COMMENTS"]
    },
    "DashboardService": {
        "affected_apis": ["/api/dashboard", "/api/dashboard/summary"],
        "affected_workflows": ["Executive Dashboard KPI", "Real-time Metrics Aggregation", "API Contract Schema"],
        "risk_level": "MEDIUM",
        "suggested_test_modules": ["API", "UI", "CONTRACT"]
    }
}

@router.get("", response_model=List[ReleaseResponse])
def get_all_releases(db: Session = Depends(get_db)):
    releases = db.query(Release).order_by(Release.id.desc()).all()
    results = []
    for r in releases:
        try:
            comps = json.loads(r.changed_components_json)
        except Exception:
            comps = []
        results.append({
            "id": r.id,
            "version": r.version,
            "release_date": r.release_date,
            "environment": r.environment,
            "changed_components": comps,
            "commit_summary": r.commit_summary,
            "test_status": r.test_status,
            "risk_score": r.risk_score,
            "decision": r.decision,
            "created_at": r.created_at.isoformat() if r.created_at else ""
        })
    return results

@router.get("/{release_id}")
def get_release_detail(release_id: int, db: Session = Depends(get_db)):
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    try:
        comps = json.loads(release.changed_components_json)
    except Exception:
        comps = []

    # Map impact
    impact_analysis = []
    for c in comps:
        mapped = COMPONENT_IMPACT_MAP.get(c, {
            "affected_apis": [f"/api/{c.lower()}"],
            "affected_workflows": [f"{c} Standard Workflow"],
            "risk_level": "MEDIUM",
            "suggested_test_modules": ["FUNCTIONAL", "API"]
        })
        impact_analysis.append({
            "component": c,
            "affected_apis": mapped["affected_apis"],
            "affected_workflows": mapped["affected_workflows"],
            "risk_level": mapped["risk_level"],
            "suggested_test_modules": mapped["suggested_test_modules"]
        })

    defects = db.query(Defect).filter(Defect.release_id == release.id).all()
    recent_runs = db.query(TestRun).filter(TestRun.release_id == release.id).order_by(TestRun.started_at.desc()).all()

    return {
        "id": release.id,
        "version": release.version,
        "release_date": release.release_date,
        "environment": release.environment,
        "changed_components": comps,
        "commit_summary": release.commit_summary,
        "test_status": release.test_status,
        "risk_score": release.risk_score,
        "decision": release.decision,
        "impact_analysis": impact_analysis,
        "defects_count": len(defects),
        "test_runs_count": len(recent_runs)
    }

@router.get("/compare/{v1}/{v2}")
def compare_releases(v1: str, v2: str, db: Session = Depends(get_db)):
    r1 = db.query(Release).filter(Release.version == v1).first()
    r2 = db.query(Release).filter(Release.version == v2).first()
    if not r1 or not r2:
        raise HTTPException(status_code=404, detail="One or both releases not found for comparison")

    return {
        "release_1": {
            "version": r1.version,
            "decision": r1.decision,
            "risk_score": r1.risk_score,
            "test_status": r1.test_status,
            "changed_components": json.loads(r1.changed_components_json) if r1.changed_components_json else []
        },
        "release_2": {
            "version": r2.version,
            "decision": r2.decision,
            "risk_score": r2.risk_score,
            "test_status": r2.test_status,
            "changed_components": json.loads(r2.changed_components_json) if r2.changed_components_json else []
        },
        "risk_delta": r2.risk_score - r1.risk_score,
        "regression_detected": (r2.risk_score > r1.risk_score) or (r2.decision == "BLOCK" and r1.decision == "SHIP")
    }
