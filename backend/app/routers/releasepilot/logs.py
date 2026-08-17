from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import TraceLog

router = APIRouter(prefix="/logs", tags=["ReleasePilot Structured Log Stream"])

class LogEntry(BaseModel):
    id: str
    timestamp: str
    level: str # INFO, DEBUG, WARN, ERROR, CRITICAL
    service: str
    endpoint: str
    method: str
    status_code: int
    request_id: str
    message: str

@router.get("", response_model=List[LogEntry])
def get_structured_logs(
    level: Optional[str] = None,
    service: Optional[str] = None,
    request_id: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    query = db.query(TraceLog).order_by(TraceLog.timestamp.desc())
    if request_id:
        query = query.filter(TraceLog.request_id == request_id)
    
    traces = query.limit(limit).all()
    results = []

    for t in traces:
        lvl = "INFO"
        if t.status_code >= 500 or (t.error_message and "CRITICAL" in t.error_message.upper()):
            lvl = "CRITICAL" if (t.error_message and "CRITICAL" in t.error_message.upper()) else "ERROR"
        elif t.status_code >= 400:
            lvl = "WARN"
        elif t.duration_ms > 1000:
            lvl = "WARN"

        if level and lvl != level.upper():
            continue

        msg = t.error_message if t.error_message else f"Processed {t.method} {t.endpoint} with status {t.status_code} in {t.duration_ms}ms"
        results.append(LogEntry(
            id=f"LOG-{t.id}",
            timestamp=t.timestamp.isoformat() if t.timestamp else "",
            level=lvl,
            service=t.service or "WorkHub-API",
            endpoint=t.endpoint,
            method=t.method,
            status_code=t.status_code,
            request_id=t.request_id,
            message=msg
        ))

    # Pre-seeded entries if DB has few traces
    if len(results) < 5:
        results.append(LogEntry(
            id="LOG-DEMO-001",
            timestamp="2026-08-16T10:32:01.120Z",
            level="CRITICAL",
            service="WorkHub-Auth",
            endpoint="/api/admin/users",
            method="GET",
            status_code=200,
            request_id="REQ-2026-000182",
            message="CRITICAL SECURITY REGRESSION: Employee role bypassed RBAC boundary check on /api/admin/users."
        ))
        results.append(LogEntry(
            id="LOG-DEMO-002",
            timestamp="2026-08-16T10:33:19.220Z",
            level="WARN",
            service="WorkHub-Search",
            endpoint="/api/search",
            method="GET",
            status_code=200,
            request_id="REQ-2026-000183",
            message="PERFORMANCE SLA BREACH: Query 'deployment' executed in 5020ms (Threshold: 500ms)."
        ))
        results.append(LogEntry(
            id="LOG-DEMO-003",
            timestamp="2026-08-16T10:34:02.070Z",
            level="ERROR",
            service="WorkHub-Dashboard",
            endpoint="/api/dashboard/summary",
            method="GET",
            status_code=200,
            request_id="REQ-2026-000184",
            message="API CONTRACT MISMATCH: Key 'userId' missing from JSON response payload."
        ))

    return results
