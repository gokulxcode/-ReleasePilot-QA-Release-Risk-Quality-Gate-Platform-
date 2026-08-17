import time
from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.middleware.chaos import ACTIVE_CHAOS

router = APIRouter(prefix="/api-monitor", tags=["ReleasePilot API Monitor & Contract Testing"])

class EndpointHealth(BaseModel):
    id: str
    endpoint: str
    method: str
    description: str
    expected_status: int
    actual_status: int
    response_time_ms: float
    schema_status: str # VALID, MISMATCH, NOT_EVALUATED
    auth_status: str   # ENFORCED, LEAKED, PUBLIC
    result: str        # PASS, FAIL, WARNING
    error_summary: Optional[str]

class ContractValidationDetail(BaseModel):
    endpoint: str
    method: str
    expected_schema: dict
    actual_schema: dict
    status: str # PASS, REGRESSION_DETECTED
    missing_fields: List[str]
    unexpected_fields: List[str]
    severity: str
    affected_workflows: List[str]

@router.get("/endpoints", response_model=List[EndpointHealth])
def get_endpoint_health_matrix():
    chaos_auth = ACTIVE_CHAOS.get("auth_leak", False)
    chaos_search = ACTIVE_CHAOS.get("search_latency", False)
    chaos_pay = ACTIVE_CHAOS.get("payment_500", False)
    chaos_contract = ACTIVE_CHAOS.get("contract_mismatch", False)
    chaos_db = ACTIVE_CHAOS.get("db_down", False)

    endpoints = [
        EndpointHealth(
            id="EP-001",
            endpoint="/api/auth/login",
            method="POST",
            description="User authentication and JWT token issuance",
            expected_status=200,
            actual_status=200,
            response_time_ms=42.5,
            schema_status="VALID",
            auth_status="PUBLIC",
            result="PASS",
            error_summary=None
        ),
        EndpointHealth(
            id="EP-002",
            endpoint="/api/users/me",
            method="GET",
            description="Fetch authenticated user profile details",
            expected_status=200,
            actual_status=200,
            response_time_ms=28.1,
            schema_status="VALID",
            auth_status="ENFORCED",
            result="PASS",
            error_summary=None
        ),
        EndpointHealth(
            id="EP-003",
            endpoint="/api/projects",
            method="GET",
            description="List projects accessible by caller role",
            expected_status=200,
            actual_status=503 if chaos_db else 200,
            response_time_ms=51.0 if not chaos_db else 8.2,
            schema_status="VALID" if not chaos_db else "MISMATCH",
            auth_status="ENFORCED",
            result="FAIL" if chaos_db else "PASS",
            error_summary="Database connection pool unavailable" if chaos_db else None
        ),
        EndpointHealth(
            id="EP-004",
            endpoint="/api/tasks",
            method="POST",
            description="Create task with project foreign key validation",
            expected_status=201,
            actual_status=503 if chaos_db else 201,
            response_time_ms=64.8,
            schema_status="VALID",
            auth_status="ENFORCED",
            result="FAIL" if chaos_db else "PASS",
            error_summary="Database unavailable" if chaos_db else None
        ),
        EndpointHealth(
            id="EP-005",
            endpoint="/api/search",
            method="GET",
            description="Enterprise global search with SLA latency tracking",
            expected_status=200,
            actual_status=200,
            response_time_ms=5020.0 if chaos_search else 280.4,
            schema_status="VALID",
            auth_status="ENFORCED",
            result="FAIL" if chaos_search else "PASS",
            error_summary="Latency 5020ms exceeds 500ms SLA SLA (+1566% regression)" if chaos_search else None
        ),
        EndpointHealth(
            id="EP-006",
            endpoint="/api/admin/users",
            method="GET",
            description="Admin user directory (Strict RBAC)",
            expected_status=403, # For EMPLOYEE caller
            actual_status=200 if chaos_auth else 403,
            response_time_ms=35.2,
            schema_status="VALID",
            auth_status="LEAKED" if chaos_auth else "ENFORCED",
            result="FAIL" if chaos_auth else "PASS",
            error_summary="CRITICAL: Employee unauthorized access permitted with HTTP 200" if chaos_auth else None
        ),
        EndpointHealth(
            id="EP-007",
            endpoint="/api/payments/checkout",
            method="POST",
            description="Process order checkout with idempotency check",
            expected_status=200,
            actual_status=500 if chaos_pay else 200,
            response_time_ms=120.0,
            schema_status="VALID",
            auth_status="ENFORCED",
            result="FAIL" if chaos_pay else "PASS",
            error_summary="Deadlock found when attempting to write payment ledger" if chaos_pay else None
        ),
        EndpointHealth(
            id="EP-008",
            endpoint="/api/dashboard/summary",
            method="GET",
            description="Executive dashboard KPI & contract schema validation",
            expected_status=200,
            actual_status=200,
            response_time_ms=31.6,
            schema_status="MISMATCH" if chaos_contract else "VALID",
            auth_status="ENFORCED",
            result="FAIL" if chaos_contract else "PASS",
            error_summary="API Contract schema mismatch: missing 'userId', received 'id'" if chaos_contract else None
        )
    ]
    return endpoints

@router.get("/contract-validation", response_model=ContractValidationDetail)
def get_contract_validation():
    chaos_contract = ACTIVE_CHAOS.get("contract_mismatch", False)

    expected_schema = {
        "userId": "integer (required)",
        "user_name": "string (required)",
        "total_projects": "integer (required)",
        "open_tasks": "integer (required)",
        "completed_tasks": "integer (required)",
        "unread_notifications": "integer (required)"
    }

    if chaos_contract:
        actual_schema = {
            "id": "integer (unexpected)", # Breaking change!
            "user_name": "string",
            "total_projects": "integer",
            "open_tasks": "integer",
            "completed_tasks": "integer",
            "unread_notifications": "integer"
        }
        return ContractValidationDetail(
            endpoint="/api/dashboard/summary",
            method="GET",
            expected_schema=expected_schema,
            actual_schema=actual_schema,
            status="REGRESSION_DETECTED",
            missing_fields=["userId"],
            unexpected_fields=["id"],
            severity="HIGH",
            affected_workflows=["Executive Dashboard Metrics", "User Session State", "Frontend KPI Cards"]
        )
    else:
        actual_schema = {
            "userId": "integer (matches contract)",
            "user_name": "string (matches contract)",
            "total_projects": "integer (matches contract)",
            "open_tasks": "integer (matches contract)",
            "completed_tasks": "integer (matches contract)",
            "unread_notifications": "integer (matches contract)"
        }
        return ContractValidationDetail(
            endpoint="/api/dashboard/summary",
            method="GET",
            expected_schema=expected_schema,
            actual_schema=actual_schema,
            status="PASS",
            missing_fields=[],
            unexpected_fields=[],
            severity="NONE",
            affected_workflows=[]
        )
