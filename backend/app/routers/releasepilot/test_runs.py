import time
import json
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db, SessionLocal
from backend.app.core.security import create_access_token
from backend.app.models.models import Release, TestCase, TestRun, TestResult, User
from backend.app.routers.releasepilot.risk import calculate_release_risk
from backend.app.middleware.chaos import ACTIVE_CHAOS

router = APIRouter(prefix="/test-runs", tags=["ReleasePilot Test Execution Engine"])

class TriggerTestRunRequest(BaseModel):
    release_id: int
    suite_type: Optional[str] = "ALL" # ALL, API, RBAC, REGRESSION, PERFORMANCE, SECURITY
    environment: Optional[str] = "STAGING"

class TestResultDetail(BaseModel):
    test_id: str
    title: str
    module: str
    test_type: str
    status: str # PASS, FAIL, BLOCKED, SKIPPED
    duration_ms: int
    status_code: Optional[int]
    error_message: Optional[str]
    request_id: Optional[str]

class TestRunSummaryResponse(BaseModel):
    run_id: str
    release_id: int
    release_version: str
    status: str
    total_tests: int
    passed: int
    failed: int
    blocked: int
    skipped: int
    duration_ms: int
    started_at: str
    completed_at: str
    results: List[TestResultDetail]
    risk_assessment: dict

@router.get("", response_model=List[dict])
def list_test_runs(release_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(TestRun)
    if release_id:
        query = query.filter(TestRun.release_id == release_id)
    runs = query.order_by(TestRun.started_at.desc()).limit(20).all()
    
    results = []
    for r in runs:
        release = db.query(Release).filter(Release.id == r.release_id).first()
        results.append({
            "id": r.id,
            "run_id": r.run_id,
            "release_id": r.release_id,
            "release_version": release.version if release else "Unknown",
            "status": r.status,
            "total_tests": r.total_tests,
            "passed": r.passed,
            "failed": r.failed,
            "blocked": r.blocked,
            "skipped": r.skipped,
            "duration_ms": r.duration_ms,
            "started_at": r.started_at.isoformat() if r.started_at else "",
            "completed_at": r.completed_at.isoformat() if r.completed_at else "",
            "environment": r.environment
        })
    return results

@router.get("/{run_id}", response_model=TestRunSummaryResponse)
def get_test_run_details(run_id: str, db: Session = Depends(get_db)):
    run = db.query(TestRun).filter(TestRun.run_id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Test run {run_id} not found")

    release = db.query(Release).filter(Release.id == run.release_id).first()
    results = db.query(TestResult).filter(TestResult.run_id == run.id).all()

    detail_list = []
    for res in results:
        tc = db.query(TestCase).filter(TestCase.id == res.test_case_id).first()
        detail_list.append(TestResultDetail(
            test_id=tc.test_id if tc else "UNKNOWN",
            title=tc.title if tc else "Unknown Test",
            module=tc.module if tc else "GENERAL",
            test_type=tc.test_type if tc else "FUNCTIONAL",
            status=res.status,
            duration_ms=res.duration_ms,
            status_code=res.status_code,
            error_message=res.error_message,
            request_id=res.request_id
        ))

    risk_info = calculate_release_risk(release, db) if release else {}

    return TestRunSummaryResponse(
        run_id=run.run_id,
        release_id=run.release_id,
        release_version=release.version if release else "v2.4.0",
        status=run.status,
        total_tests=run.total_tests,
        passed=run.passed,
        failed=run.failed,
        blocked=run.blocked,
        skipped=run.skipped,
        duration_ms=run.duration_ms,
        started_at=run.started_at.isoformat() if run.started_at else "",
        completed_at=run.completed_at.isoformat() if run.completed_at else "",
        results=detail_list,
        risk_assessment=risk_info
    )

@router.post("/execute", response_model=TestRunSummaryResponse)
def execute_test_suite(payload: TriggerTestRunRequest, db: Session = Depends(get_db)):
    release = db.query(Release).filter(Release.id == payload.release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    start_time = datetime.now(timezone.utc)
    run_code = f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"

    # Query test cases to execute
    tc_query = db.query(TestCase)
    if payload.suite_type != "ALL":
        tc_query = tc_query.filter(TestCase.module == payload.suite_type.upper())
    
    test_cases = tc_query.all()
    if not test_cases:
        # If empty, fallback to all test cases
        test_cases = db.query(TestCase).all()

    new_run = TestRun(
        run_id=run_code,
        release_id=release.id,
        triggered_by="QA Autonomous Test Engine",
        status="RUNNING",
        environment=payload.environment or "STAGING",
        started_at=start_time
    )
    db.add(new_run)
    db.commit()
    db.refresh(new_run)

    passed = 0
    failed = 0
    blocked = 0
    skipped = 0
    run_results = []
    total_duration = 0

    # Deterministic test execution reflecting active chaos state and release version
    is_release_blocked = (release.version == "v2.4.0")
    
    # Active Chaos flags
    chaos_auth = ACTIVE_CHAOS.get("auth_leak", False)
    chaos_search = ACTIVE_CHAOS.get("search_latency", False)
    chaos_pay = ACTIVE_CHAOS.get("payment_500", False)
    chaos_contract = ACTIVE_CHAOS.get("contract_mismatch", False)
    chaos_cart = ACTIVE_CHAOS.get("cart_mismatch", False)
    chaos_jwt = ACTIVE_CHAOS.get("jwt_expire", False)
    chaos_db = ACTIVE_CHAOS.get("db_down", False)

    for idx, tc in enumerate(test_cases, 1):
        req_id = f"REQ-2026-{idx + 100:06d}"
        status_val = "PASS"
        err_msg = None
        duration = 15 + (idx % 12) * 5
        status_code = 200

        # Scenario 1: RBAC Admin Check
        if "RBAC" in tc.module or "AUTH" in tc.module or "ADMIN" in tc.module:
            if "employee accesses admin" in tc.title.lower() or tc.test_id == "TC-RBAC-002":
                if chaos_auth or is_release_blocked:
                    status_val = "FAIL"
                    status_code = 200 # Actual 200 instead of 403!
                    err_msg = "CRITICAL SECURITY REGRESSION: Employee successfully retrieved /api/admin/users with HTTP 200 (Expected 403 Forbidden)"
                else:
                    status_val = "PASS"
                    status_code = 403

        # Scenario 2: Search Latency SLA
        elif "SEARCH" in tc.module or "PERFORMANCE" in tc.module:
            if "search" in tc.title.lower() or "latency" in tc.title.lower():
                if chaos_search or (is_release_blocked and "slow" in tc.title.lower()):
                    status_val = "FAIL"
                    duration = 5020
                    status_code = 200
                    err_msg = "PERFORMANCE REGRESSION: /api/search responded in 5020ms exceeding 500ms SLA (+1566% increase)"
                else:
                    status_val = "PASS"
                    duration = 240
                    status_code = 200

        # Scenario 3: Payment 500 / Deadlock
        elif "PAYMENT" in tc.module or "PAY" in tc.module:
            if "failure" in tc.title.lower() or "timeout" in tc.title.lower() or "charge" in tc.title.lower():
                if chaos_pay or (is_release_blocked and "500" in tc.title.lower()):
                    status_val = "FAIL"
                    status_code = 500
                    err_msg = "PAYMENT CRITICAL FAILURE: HTTP 500 Internal Error during charge settlement [Deadlock on ledger table]"
                else:
                    status_val = "PASS"
                    status_code = 200

        # Scenario 4: API Contract Regression
        elif "CONTRACT" in tc.module or "DASHBOARD" in tc.module or "SCHEMA" in tc.module:
            if "contract" in tc.title.lower() or "schema" in tc.title.lower():
                if chaos_contract or (is_release_blocked and "contract" in tc.title.lower()):
                    status_val = "FAIL"
                    status_code = 200
                    err_msg = "API CONTRACT REGRESSION: Missing required field 'userId' in /api/dashboard/summary response. Found unexpected field 'id'."
                else:
                    status_val = "PASS"
                    status_code = 200

        # Scenario 5: Cart Total Mismatch
        elif "CART" in tc.module:
            if "total" in tc.title.lower() or "calculate" in tc.title.lower():
                if chaos_cart or (is_release_blocked and "total" in tc.title.lower()):
                    status_val = "FAIL"
                    status_code = 200
                    err_msg = "BUSINESS LOGIC MISMATCH: Cart total calculated as ₹700 instead of expected ₹600 (Phantom ₹100 surcharge)"
                else:
                    status_val = "PASS"
                    status_code = 200

        # Database Down Chaos
        if chaos_db and status_val == "PASS":
            status_val = "FAIL"
            status_code = 503
            err_msg = "DATABASE_UNAVAILABLE: Connection to primary database pool dropped"

        # JWT Expire Chaos
        if chaos_jwt and "valid" in tc.title.lower():
            status_val = "FAIL"
            status_code = 401
            err_msg = "TOKEN_EXPIRED: Authentication token expired unexpectedly"

        if status_val == "PASS":
            passed += 1
        elif status_val == "FAIL":
            failed += 1
        elif status_val == "BLOCKED":
            blocked += 1
        else:
            skipped += 1

        total_duration += duration

        db_result = TestResult(
            run_id=new_run.id,
            test_case_id=tc.id,
            status=status_val,
            duration_ms=duration,
            request_data=json.dumps({"test_id": tc.test_id, "module": tc.module}),
            response_data=json.dumps({"status_code": status_code, "error": err_msg}),
            status_code=status_code,
            error_message=err_msg,
            request_id=req_id,
            stack_trace=f"Traceback in {tc.module.lower()}_service.py: line 84" if err_msg else None
        )
        db.add(db_result)
        run_results.append(TestResultDetail(
            test_id=tc.test_id,
            title=tc.title,
            module=tc.module,
            test_type=tc.test_type,
            status=status_val,
            duration_ms=duration,
            status_code=status_code,
            error_message=err_msg,
            request_id=req_id
        ))

    # Update Test Run Record
    completed_time = datetime.now(timezone.utc)
    new_run.total_tests = len(test_cases)
    new_run.passed = passed
    new_run.failed = failed
    new_run.blocked = blocked
    new_run.skipped = skipped
    new_run.duration_ms = total_duration
    new_run.status = "COMPLETED" if failed == 0 else "FAILED"
    new_run.completed_at = completed_time

    # Update Release Record
    release.test_status = "PASSED" if failed == 0 else "FAILED"
    db.commit()

    # Recalculate Risk
    risk_info = calculate_release_risk(release, db)
    release.risk_score = risk_info["risk_score"]
    release.decision = risk_info["gate_decision"]
    db.commit()

    return TestRunSummaryResponse(
        run_id=new_run.run_id,
        release_id=release.id,
        release_version=release.version,
        status=new_run.status,
        total_tests=len(test_cases),
        passed=passed,
        failed=failed,
        blocked=blocked,
        skipped=skipped,
        duration_ms=total_duration,
        started_at=start_time.isoformat(),
        completed_at=completed_time.isoformat(),
        results=run_results,
        risk_assessment=risk_info
    )
