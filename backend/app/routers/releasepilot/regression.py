from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Release, TestRun, TestCase, TestResult

router = APIRouter(prefix="/regression", tags=["ReleasePilot Regression Engine"])

class RegressionTestDiff(BaseModel):
    test_id: str
    title: str
    module: str
    baseline_status: str # PASS, FAIL
    current_status: str  # PASS, FAIL
    is_regression: bool
    difference_note: str

class RegressionComparisonResponse(BaseModel):
    baseline_release: str
    current_release: str
    baseline_pass_rate: float
    current_pass_rate: float
    pass_rate_delta: float
    total_regressions_detected: int
    critical_security_regressions: int
    performance_regressions: int
    api_contract_regressions: int
    regression_matrix: List[RegressionTestDiff]

@router.get("/{release_id}", response_model=RegressionComparisonResponse)
def get_release_regression_analysis(release_id: int, db: Session = Depends(get_db)):
    current_release = db.query(Release).filter(Release.id == release_id).first()
    if not current_release:
        raise HTTPException(status_code=404, detail="Release not found")

    is_blocked_v24 = (current_release.version == "v2.4.0")

    # Golden dataset regression comparison
    sample_tests = [
        ("TC-AUTH-001", "Valid Employee Login with JWT", "AUTH", "PASS", "PASS", False, "No change"),
        ("TC-AUTH-002", "Reject Empty Password on Login", "AUTH", "PASS", "PASS", False, "No change"),
        ("TC-RBAC-001", "Admin full access to all system APIs", "RBAC", "PASS", "PASS", False, "No change"),
        ("TC-RBAC-002", "Employee blocked from /api/admin/users", "RBAC", "PASS", "FAIL" if is_blocked_v24 else "PASS", is_blocked_v24, "REGRESSION: Expected HTTP 403 Forbidden, Actual HTTP 200 OK (Security Leak)"),
        ("TC-RBAC-003", "Manager blocked from deleting projects", "RBAC", "PASS", "PASS", False, "No change"),
        ("TC-SRCH-001", "Global search under 500ms SLA", "SEARCH", "PASS", "FAIL" if is_blocked_v24 else "PASS", is_blocked_v24, "REGRESSION: Latency increased from 280ms to 5020ms (+1566%)"),
        ("TC-CONT-001", "Dashboard summary API schema contract", "CONTRACT", "PASS", "FAIL" if is_blocked_v24 else "PASS", is_blocked_v24, "REGRESSION: Contract missing 'userId', received 'id'"),
        ("TC-CART-001", "Cart total price sum calculation", "CART", "PASS", "FAIL" if is_blocked_v24 else "PASS", is_blocked_v24, "REGRESSION: Arithmetic total mismatch (Calculated ₹700, Expected ₹600)"),
        ("TC-PAY-001", "Checkout with idempotency token replay", "PAYMENT", "PASS", "PASS", False, "No change"),
        ("TC-PAY-002", "Payment settlement transaction lock", "PAYMENT", "PASS", "FAIL" if is_blocked_v24 else "PASS", is_blocked_v24, "REGRESSION: Deadlock on ledger table causing HTTP 500"),
        ("TC-PROJ-001", "Create project with valid payload", "PROJECTS", "PASS", "PASS", False, "No change"),
        ("TC-TASK-001", "Create task with foreign key project check", "TASKS", "PASS", "PASS", False, "No change"),
        ("TC-COMM-001", "Prevent duplicate comment flood", "COMMENTS", "PASS", "PASS", False, "No change"),
        ("TC-NOTIF-001", "Deliver task assignment notification", "NOTIFICATIONS", "PASS", "PASS", False, "No change")
    ]

    diff_list = []
    regressions_count = 0
    sec_regressions = 0
    perf_regressions = 0
    contract_regressions = 0

    for tid, title, module, base_st, curr_st, is_reg, note in sample_tests:
        if is_reg:
            regressions_count += 1
            if module == "RBAC" or module == "AUTH":
                sec_regressions += 1
            elif module == "SEARCH":
                perf_regressions += 1
            elif module == "CONTRACT":
                contract_regressions += 1

        diff_list.append(RegressionTestDiff(
            test_id=tid,
            title=title,
            module=module,
            baseline_status=base_st,
            current_status=curr_st,
            is_regression=is_reg,
            difference_note=note
        ))

    base_pass = 98.0
    curr_pass = 86.4 if is_blocked_v24 else 100.0
    delta = round(curr_pass - base_pass, 1)

    return RegressionComparisonResponse(
        baseline_release="v2.3.0",
        current_release=current_release.version,
        baseline_pass_rate=base_pass,
        current_pass_rate=curr_pass,
        pass_rate_delta=delta,
        total_regressions_detected=regressions_count,
        critical_security_regressions=sec_regressions,
        performance_regressions=perf_regressions,
        api_contract_regressions=contract_regressions,
        regression_matrix=diff_list
    )
