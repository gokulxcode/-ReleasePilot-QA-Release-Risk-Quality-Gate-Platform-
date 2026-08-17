from typing import Dict, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.app.middleware.chaos import ACTIVE_CHAOS, get_chaos_state, set_chaos_flag, reset_all_chaos

router = APIRouter(prefix="/failure", tags=["ReleasePilot QA Chaos & Failure Lab"])

class ToggleFailureRequest(BaseModel):
    failure_key: str
    active: bool

class ChaosStatusItem(BaseModel):
    key: str
    name: str
    description: str
    is_active: bool
    affected_endpoint: str
    category: str # SECURITY, PERFORMANCE, BACKEND_ERROR, CONTRACT, LOGIC, INFRASTRUCTURE

CHAOS_METADATA = {
    "auth_leak": {
        "name": "Simulate RBAC Permission Leak",
        "description": "Bypasses admin role verification on /api/admin/users, causing the backend to return HTTP 200 OK to EMPLOYEE role.",
        "affected_endpoint": "GET /api/admin/users",
        "category": "SECURITY"
    },
    "search_latency": {
        "name": "Inject Search API Latency (+1500%)",
        "description": "Injects 5000ms delay on /api/search to simulate query plan degradation and breach 500ms SLA.",
        "affected_endpoint": "GET /api/search",
        "category": "PERFORMANCE"
    },
    "payment_500": {
        "name": "Inject Payment Settlement 500 Error",
        "description": "Simulates database deadlock on ledger table during transaction settlement, throwing HTTP 500 Internal Error.",
        "affected_endpoint": "POST /api/payments/checkout",
        "category": "BACKEND_ERROR"
    },
    "contract_mismatch": {
        "name": "Inject API Contract Schema Regression",
        "description": "Mutates /api/dashboard/summary response JSON: replaces expected 'userId' field with unexpected 'id' field.",
        "affected_endpoint": "GET /api/dashboard/summary",
        "category": "CONTRACT"
    },
    "cart_mismatch": {
        "name": "Simulate Business Logic Calculation Mismatch",
        "description": "Adds a phantom ₹100 surcharge to cart total calculation (100+200+300 returns ₹700 instead of ₹600).",
        "affected_endpoint": "POST /api/payments/calculate-cart",
        "category": "LOGIC"
    },
    "jwt_expire": {
        "name": "Simulate Expired JWT Authentication Rejection",
        "description": "Forces JWT token signature validation to reject valid tokens with HTTP 401 TOKEN_EXPIRED.",
        "affected_endpoint": "ALL Protected Routes",
        "category": "SECURITY"
    },
    "db_down": {
        "name": "Simulate Database Connection Pool Dropout",
        "description": "Simulates primary database connection timeout [SQLSTATE HY000 (2002)] returning HTTP 503.",
        "affected_endpoint": "/api/projects & /api/tasks",
        "category": "INFRASTRUCTURE"
    },
    "network_timeout": {
        "name": "Simulate Upstream Microservice Timeout (504)",
        "description": "Simulates gateway timeout after 30s upstream latency returning HTTP 504 Gateway Timeout.",
        "affected_endpoint": "/api/payments & /api/search",
        "category": "INFRASTRUCTURE"
    }
}

@router.get("/status")
def get_failure_lab_status():
    current_state = get_chaos_state()
    items = []
    for k, v in current_state.items():
        meta = CHAOS_METADATA.get(k, {
            "name": k,
            "description": "Controlled failure injection",
            "affected_endpoint": "/api/*",
            "category": "GENERAL"
        })
        items.append({
            "key": k,
            "name": meta["name"],
            "description": meta["description"],
            "is_active": v,
            "affected_endpoint": meta["affected_endpoint"],
            "category": meta["category"]
        })
    return {
        "active_failures_count": sum(1 for v in current_state.values() if v),
        "total_failures_available": len(items),
        "failures": items
    }

@router.post("/toggle")
def toggle_failure(payload: ToggleFailureRequest):
    if payload.failure_key not in ACTIVE_CHAOS:
        raise HTTPException(status_code=400, detail=f"Invalid failure key: {payload.failure_key}")
    
    updated = set_chaos_flag(payload.failure_key, payload.active)
    return {
        "status": "SUCCESS",
        "failure_key": payload.failure_key,
        "is_active": updated[payload.failure_key],
        "message": f"Failure '{payload.failure_key}' {'activated' if payload.active else 'deactivated'} successfully"
    }

@router.post("/reset")
def reset_failures():
    reset_all_chaos()
    return {
        "status": "SUCCESS",
        "message": "All injected chaos failures have been reset to normal state."
    }
