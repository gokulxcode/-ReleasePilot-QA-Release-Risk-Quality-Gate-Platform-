import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import TraceLog
from backend.app.middleware.correlation import RECENT_TRACES

router = APIRouter(prefix="/traces", tags=["ReleasePilot Request Traces"])

class TraceSummary(BaseModel):
    request_id: str
    timestamp: str
    service: str
    endpoint: str
    method: str
    status_code: int
    duration_ms: float
    client_ip: Optional[str]
    has_error: bool

class TraceDetailResponse(BaseModel):
    request_id: str
    timestamp: str
    service: str
    endpoint: str
    method: str
    status_code: int
    duration_ms: float
    client_ip: Optional[str]
    request_body: Optional[str]
    response_body: Optional[str]
    logs: List[dict]
    sql_queries: List[str]
    error_message: Optional[str]

@router.get("", response_model=List[TraceSummary])
def get_all_traces(limit: int = 50, db: Session = Depends(get_db)):
    # Combine in-memory recent traces with DB traces
    db_traces = db.query(TraceLog).order_by(TraceLog.timestamp.desc()).limit(limit).all()
    
    seen_ids = set()
    results = []

    # First from in-memory fast buffer
    for t in RECENT_TRACES[:limit]:
        if t["request_id"] not in seen_ids:
            seen_ids.add(t["request_id"])
            results.append(TraceSummary(
                request_id=t["request_id"],
                timestamp=t["timestamp"],
                service=t["service"],
                endpoint=t["endpoint"],
                method=t["method"],
                status_code=t["status_code"],
                duration_ms=t["duration_ms"],
                client_ip=t.get("client_ip"),
                has_error=t["status_code"] >= 400 or bool(t.get("error_message"))
            ))

    # Then from DB
    for t in db_traces:
        if t.request_id not in seen_ids and len(results) < limit:
            seen_ids.add(t.request_id)
            results.append(TraceSummary(
                request_id=t.request_id,
                timestamp=t.timestamp.isoformat() if t.timestamp else "",
                service=t.service,
                endpoint=t.endpoint,
                method=t.method,
                status_code=t.status_code,
                duration_ms=t.duration_ms,
                client_ip=t.client_ip,
                has_error=t.status_code >= 400 or bool(t.error_message)
            ))

    # If empty, provide seeded demo traces
    if not results:
        results.append(TraceSummary(
            request_id="REQ-2026-000182",
            timestamp="2026-08-16T10:32:01.100Z",
            service="WorkHub-API",
            endpoint="/api/admin/users",
            method="GET",
            status_code=200,
            duration_ms=35.2,
            client_ip="127.0.0.1",
            has_error=True
        ))
        results.append(TraceSummary(
            request_id="REQ-2026-000183",
            timestamp="2026-08-16T10:33:14.200Z",
            service="WorkHub-API",
            endpoint="/api/search?q=deployment",
            method="GET",
            status_code=200,
            duration_ms=5020.0,
            client_ip="127.0.0.1",
            has_error=True
        ))

    return results

@router.get("/{request_id}", response_model=TraceDetailResponse)
def get_trace_by_id(request_id: str, db: Session = Depends(get_db)):
    # Check in-memory buffer
    for t in RECENT_TRACES:
        if t["request_id"] == request_id:
            return TraceDetailResponse(
                request_id=t["request_id"],
                timestamp=t["timestamp"],
                service=t["service"],
                endpoint=t["endpoint"],
                method=t["method"],
                status_code=t["status_code"],
                duration_ms=t["duration_ms"],
                client_ip=t.get("client_ip"),
                request_body=t.get("request_body"),
                response_body=t.get("response_body"),
                logs=t.get("logs", []),
                sql_queries=t.get("sql_queries", []),
                error_message=t.get("error_message")
            )

    # Check DB
    db_trace = db.query(TraceLog).filter(TraceLog.request_id == request_id).first()
    if db_trace:
        logs = []
        sql_queries = []
        try:
            if db_trace.logs_json:
                logs = json.loads(db_trace.logs_json)
        except Exception:
            pass
        try:
            if db_trace.sql_queries_json:
                sql_queries = json.loads(db_trace.sql_queries_json)
        except Exception:
            pass

        return TraceDetailResponse(
            request_id=db_trace.request_id,
            timestamp=db_trace.timestamp.isoformat() if db_trace.timestamp else "",
            service=db_trace.service,
            endpoint=db_trace.endpoint,
            method=db_trace.method,
            status_code=db_trace.status_code,
            duration_ms=db_trace.duration_ms,
            client_ip=db_trace.client_ip,
            request_body=db_trace.request_body,
            response_body=db_trace.response_body,
            logs=logs,
            sql_queries=sql_queries,
            error_message=db_trace.error_message
        )

    # Fallback mock for demo request_ids
    if "182" in request_id:
        return TraceDetailResponse(
            request_id=request_id,
            timestamp="2026-08-16T10:32:01.100Z",
            service="WorkHub-API",
            endpoint="/api/admin/users",
            method="GET",
            status_code=200,
            duration_ms=35.2,
            client_ip="127.0.0.1",
            request_body=None,
            response_body="[{\"id\":1,\"email\":\"admin@workhub.com\"},{\"id\":2,\"email\":\"manager@workhub.com\"}]",
            logs=[
                {"time": "10:32:01.104", "message": "Client request received: GET /api/admin/users"},
                {"time": "10:32:01.108", "message": "JWT Token verified for employee@workhub.com (Role: EMPLOYEE)"},
                {"time": "10:32:01.112", "message": "RBAC check bypassed due to simulated permission leak in auth middleware"},
                {"time": "10:32:01.120", "message": "Emitted HTTP 200 OK containing restricted user records"}
            ],
            sql_queries=["SELECT id, email, full_name, role FROM users ORDER BY id ASC"],
            error_message="CRITICAL SECURITY REGRESSION: Employee allowed access to Admin User Directory."
        )

    raise HTTPException(status_code=404, detail=f"Trace with Request ID '{request_id}' not found")
