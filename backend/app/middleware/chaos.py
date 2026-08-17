import asyncio
import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

# Active chaos state dictionary
ACTIVE_CHAOS = {
    "auth_leak": False,          # EMPLOYEE can access /api/admin/users
    "search_latency": False,     # /api/search delayed by 5000ms
    "payment_500": False,        # /api/payments/charge throws 500 Internal Error
    "contract_mismatch": False,  # /api/dashboard returns 'id' instead of 'userId'
    "cart_mismatch": False,      # Cart calculation returns 700 instead of 600
    "jwt_expire": False,         # Force JWT token validation failure
    "db_down": False,            # Database unavailable simulation 503
    "network_timeout": False     # Network timeout simulation 504
}

def get_chaos_state() -> dict:
    return ACTIVE_CHAOS.copy()

def set_chaos_flag(key: str, active: bool) -> dict:
    if key in ACTIVE_CHAOS:
        ACTIVE_CHAOS[key] = active
    return ACTIVE_CHAOS.copy()

def reset_all_chaos() -> dict:
    for key in ACTIVE_CHAOS:
        ACTIVE_CHAOS[key] = False
    return ACTIVE_CHAOS.copy()

class ChaosInjectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        req_id = getattr(request.state, "request_id", "REQ-CHAOS-000")
        path = request.url.path

        # 1. Simulate Database Down 503
        if ACTIVE_CHAOS.get("db_down") and ("/workhub/" in path or "/api/projects" in path or "/api/tasks" in path):
            return JSONResponse(
                status_code=503,
                content={
                    "error": {
                        "code": "DATABASE_UNAVAILABLE",
                        "message": "Connection to MySQL primary instance pool timed out [SQLSTATE HY000 (2002)]",
                        "request_id": req_id,
                        "layer": "DATABASE",
                        "injected": True
                    }
                }
            )

        # 2. Simulate Network Gateway Timeout 504
        if ACTIVE_CHAOS.get("network_timeout") and ("/payments" in path or "/search" in path):
            await asyncio.sleep(0.5)
            return JSONResponse(
                status_code=504,
                content={
                    "error": {
                        "code": "GATEWAY_TIMEOUT",
                        "message": "Upstream microservice timed out after 30000ms",
                        "request_id": req_id,
                        "layer": "GATEWAY",
                        "injected": True
                    }
                }
            )

        # 3. Simulate Search Latency (5000ms delay)
        if ACTIVE_CHAOS.get("search_latency") and ("/search" in path):
            # In live UI, delay by 3.5 seconds so demo is responsive yet clearly demonstrates 1000%+ regression
            await asyncio.sleep(3.5)

        # 4. Simulate Payment 500 Failure
        if ACTIVE_CHAOS.get("payment_500") and ("/payments" in path or "/checkout" in path):
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "PAYMENT_GATEWAY_DEADLOCK",
                        "message": "Payment processor transaction rollback: Deadlock found when trying to acquire lock on ledger table",
                        "request_id": req_id,
                        "layer": "BACKEND_SERVICE",
                        "injected": True
                    }
                }
            )

        # 5. Simulate Expired JWT Token (401)
        if ACTIVE_CHAOS.get("jwt_expire") and ("/auth/me" in path or "/projects" in path or "/tasks" in path):
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": {
                            "code": "TOKEN_EXPIRED",
                            "message": "Signature has expired. Token exp: 1713292800",
                            "request_id": req_id,
                            "layer": "AUTH_MIDDLEWARE",
                            "injected": True
                        }
                    }
                )

        response = await call_next(request)
        return response
