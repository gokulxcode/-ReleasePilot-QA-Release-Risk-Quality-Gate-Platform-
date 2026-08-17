import time
import json
import uuid
from datetime import datetime, timezone
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse
from backend.app.core.database import SessionLocal
from backend.app.models.models import TraceLog

# In-memory fast trace cache for quick UI querying
RECENT_TRACES = []
MAX_RECENT_TRACES = 200

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Generate or capture Request ID
        req_id = request.headers.get("X-Request-ID")
        if not req_id:
            counter = len(RECENT_TRACES) + 101
            req_id = f"REQ-2026-{counter:06d}"
        
        request.state.request_id = req_id
        start_time = time.perf_counter()
        timestamp = datetime.now(timezone.utc)
        
        # Read request body if available without consuming stream completely
        req_body_str = None
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body_bytes = await request.body()
                req_body_str = body_bytes.decode("utf-8", errors="ignore")
                # Reset receive so downstream endpoints can read body
                async def receive():
                    return {"type": "http.request", "body": body_bytes}
                request._receive = receive
            except Exception:
                pass

        step_logs = [
            {"time": timestamp.strftime("%H:%M:%S.%f")[:-3], "message": f"Browser/Client request received: {request.method} {request.url.path}"},
            {"time": timestamp.strftime("%H:%M:%S.%f")[:-3], "message": f"Correlation ID assigned: {req_id}"},
            {"time": timestamp.strftime("%H:%M:%S.%f")[:-3], "message": f"Middleware chain dispatched"}
        ]
        sql_queries = []

        response = None
        error_msg = None
        try:
            response = await call_next(request)
        except Exception as exc:
            error_msg = str(exc)
            step_logs.append({
                "time": datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3],
                "message": f"Unhandled Exception in pipeline: {error_msg}"
            })
            raise exc
        finally:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            status_code = response.status_code if response else 500
            
            step_logs.append({
                "time": datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3],
                "message": f"Response generated: HTTP {status_code} ({duration_ms}ms)"
            })

            # Record sample SQL queries if applicable for demo explainability
            if "/tasks" in request.url.path and request.method == "POST":
                sql_queries.append("SELECT * FROM projects WHERE id = :project_id")
                sql_queries.append("INSERT INTO tasks (title, description, project_id, status) VALUES (...)")
            elif "/admin/users" in request.url.path:
                sql_queries.append("SELECT id, email, full_name, role FROM users ORDER BY id ASC")
            elif "/search" in request.url.path:
                sql_queries.append("SELECT * FROM projects WHERE name LIKE :q OR description LIKE :q")
                sql_queries.append("SELECT * FROM tasks WHERE title LIKE :q OR description LIKE :q")

            # Persist trace in memory and DB
            trace_entry = {
                "request_id": req_id,
                "timestamp": timestamp.isoformat(),
                "service": "WorkHub-API",
                "endpoint": request.url.path,
                "method": request.method,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "client_ip": request.client.host if request.client else "127.0.0.1",
                "request_body": req_body_str,
                "response_body": None, # Kept light for memory
                "logs": step_logs,
                "sql_queries": sql_queries,
                "error_message": error_msg
            }
            RECENT_TRACES.insert(0, trace_entry)
            if len(RECENT_TRACES) > MAX_RECENT_TRACES:
                RECENT_TRACES.pop()

            # Async DB write if non-static route
            if not request.url.path.startswith("/assets") and not request.url.path.startswith("/vite"):
                try:
                    db = SessionLocal()
                    db_trace = TraceLog(
                        request_id=req_id,
                        timestamp=timestamp,
                        service="WorkHub-API",
                        endpoint=request.url.path,
                        method=request.method,
                        status_code=status_code,
                        duration_ms=duration_ms,
                        client_ip=request.client.host if request.client else "127.0.0.1",
                        request_body=req_body_str,
                        response_body=None,
                        logs_json=json.dumps(step_logs),
                        sql_queries_json=json.dumps(sql_queries),
                        error_message=error_msg
                    )
                    db.add(db_trace)
                    db.commit()
                    db.close()
                except Exception:
                    pass

        if response:
            response.headers["X-Request-ID"] = req_id
            response.headers["X-Response-Time-Ms"] = str(duration_ms)
        return response
