from typing import List, Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Release, TestRun, Defect, TestCase

router = APIRouter(prefix="/observability", tags=["ReleasePilot Observability & Metrics"])

@router.get("/metrics")
def get_observability_metrics(db: Session = Depends(get_db)):
    releases = db.query(Release).all()
    test_cases = db.query(TestCase).all()
    defects = db.query(Defect).all()

    # QA Test Pyramid Breakdown
    pyramid_data = [
        {"layer": "UI / E2E Playwright", "count": 16, "percentage": 15, "speed": "Slow (~15s)", "cost": "High", "color": "#f59e0b"},
        {"layer": "API & Integration Tests", "count": 36, "percentage": 35, "speed": "Medium (~2s)", "cost": "Medium", "color": "#3b82f6"},
        {"layer": "Backend Unit & Core Logic", "count": 52, "percentage": 50, "speed": "Fast (<100ms)", "cost": "Low", "color": "#10b981"}
    ]

    # Historical Release Trends
    trend_history = [
        {"release": "v2.2.0", "pass_rate": 99.2, "risk_score": 10, "decision": "SHIP", "avg_latency_ms": 210},
        {"release": "v2.3.0", "pass_rate": 98.4, "risk_score": 14, "decision": "SHIP", "avg_latency_ms": 240},
        {"release": "v2.4.0", "pass_rate": 86.4, "risk_score": 87, "decision": "BLOCK", "avg_latency_ms": 820},
        {"release": "v2.5.0", "pass_rate": 100.0, "risk_score": 8, "decision": "SHIP", "avg_latency_ms": 195}
    ]

    # Failure Categories Breakdown
    failure_categories = [
        {"category": "Authorization & RBAC Leaks", "count": 2, "percentage": 30, "color": "#ef4444"},
        {"category": "Payment Transaction Deadlocks", "count": 2, "percentage": 30, "color": "#f97316"},
        {"category": "Search SLA Latency Breaches", "count": 1, "percentage": 15, "color": "#eab308"},
        {"category": "API Contract Schema Breaking", "count": 1, "percentage": 15, "color": "#8b5cf6"},
        {"category": "Cart Business Logic Calculation", "count": 1, "percentage": 10, "color": "#06b6d4"}
    ]

    # Latency percentiles
    latency_percentiles = {
        "p50": 32.4,
        "p90": 110.0,
        "p95": 280.0,
        "p99": 5020.0
    }

    return {
        "total_test_cases": len(test_cases),
        "total_releases_tracked": len(releases),
        "active_defects_count": len([d for d in defects if d.status == "OPEN"]),
        "pyramid": pyramid_data,
        "trends": trend_history,
        "failure_categories": failure_categories,
        "latency_percentiles": latency_percentiles
    }
