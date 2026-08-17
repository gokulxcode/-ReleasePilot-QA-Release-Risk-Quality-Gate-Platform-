from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.middleware.correlation import CorrelationIdMiddleware
from backend.app.middleware.chaos import ChaosInjectionMiddleware
from backend.app.seed_data import init_db_and_seed

# WorkHub Routers
from backend.app.routers.workhub.auth import router as workhub_auth_router
from backend.app.routers.workhub.projects import router as workhub_projects_router
from backend.app.routers.workhub.tasks import router as workhub_tasks_router
from backend.app.routers.workhub.comments import router as workhub_comments_router
from backend.app.routers.workhub.search import router as workhub_search_router
from backend.app.routers.workhub.notifications import router as workhub_notifications_router
from backend.app.routers.workhub.admin import router as workhub_admin_router
from backend.app.routers.workhub.payments import router as workhub_payments_router
from backend.app.routers.workhub.dashboard import router as workhub_dashboard_router

# ReleasePilot QA Platform Routers
from backend.app.routers.releasepilot.releases import router as rp_releases_router
from backend.app.routers.releasepilot.risk import router as rp_risk_router
from backend.app.routers.releasepilot.test_cases import router as rp_test_cases_router
from backend.app.routers.releasepilot.test_runs import router as rp_test_runs_router
from backend.app.routers.releasepilot.api_monitor import router as rp_api_monitor_router
from backend.app.routers.releasepilot.permissions import router as rp_permissions_router
from backend.app.routers.releasepilot.failure_lab import router as rp_failure_lab_router
from backend.app.routers.releasepilot.rca import router as rp_rca_router
from backend.app.routers.releasepilot.traces import router as rp_traces_router
from backend.app.routers.releasepilot.defects import router as rp_defects_router
from backend.app.routers.releasepilot.regression import router as rp_regression_router
from backend.app.routers.releasepilot.release_gate import router as rp_release_gate_router
from backend.app.routers.releasepilot.observability import router as rp_observability_router
from backend.app.routers.releasepilot.logs import router as rp_logs_router
from backend.app.routers.releasepilot.targets import router as rp_targets_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB schema & seed demo datasets on startup
    init_db_and_seed()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="ReleasePilot — Intelligent QA Release Risk & Autonomous Quality Gate Platform along with WorkHub Target Application",
    lifespan=lifespan
)

# 1. Attach CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Attach QA Middleware Chain
app.add_middleware(ChaosInjectionMiddleware)
app.add_middleware(CorrelationIdMiddleware)

# 3. Mount WorkHub Target Application Endpoints (at /api and /api/workhub)
app.include_router(workhub_auth_router, prefix="/api")
app.include_router(workhub_projects_router, prefix="/api")
app.include_router(workhub_tasks_router, prefix="/api")
app.include_router(workhub_comments_router, prefix="/api")
app.include_router(workhub_search_router, prefix="/api")
app.include_router(workhub_notifications_router, prefix="/api")
app.include_router(workhub_admin_router, prefix="/api")
app.include_router(workhub_payments_router, prefix="/api")
app.include_router(workhub_dashboard_router, prefix="/api")

# Also alias under /api/workhub for clear namespacing
app.include_router(workhub_auth_router, prefix="/api/workhub")
app.include_router(workhub_projects_router, prefix="/api/workhub")
app.include_router(workhub_tasks_router, prefix="/api/workhub")
app.include_router(workhub_comments_router, prefix="/api/workhub")
app.include_router(workhub_search_router, prefix="/api/workhub")
app.include_router(workhub_notifications_router, prefix="/api/workhub")
app.include_router(workhub_admin_router, prefix="/api/workhub")
app.include_router(workhub_payments_router, prefix="/api/workhub")
app.include_router(workhub_dashboard_router, prefix="/api/workhub")

# 4. Mount ReleasePilot QA Platform Endpoints
app.include_router(rp_releases_router, prefix="/api")
app.include_router(rp_risk_router, prefix="/api")
app.include_router(rp_test_cases_router, prefix="/api")
app.include_router(rp_test_runs_router, prefix="/api")
app.include_router(rp_api_monitor_router, prefix="/api")
app.include_router(rp_permissions_router, prefix="/api")
app.include_router(rp_failure_lab_router, prefix="/api")
app.include_router(rp_rca_router, prefix="/api")
app.include_router(rp_traces_router, prefix="/api")
app.include_router(rp_defects_router, prefix="/api")
app.include_router(rp_regression_router, prefix="/api")
app.include_router(rp_release_gate_router, prefix="/api")
app.include_router(rp_observability_router, prefix="/api")
app.include_router(rp_logs_router, prefix="/api")
app.include_router(rp_targets_router, prefix="/api")

@app.get("/api/health")
def health_check():
    return {
        "status": "OPERATIONAL",
        "platform": "ReleasePilot QA Platform",
        "target_system": "WorkHub Enterprise Application",
        "version": settings.VERSION
    }

@app.get("/")
def root_redirect():
    return {
        "message": "ReleasePilot QA Engine is running.",
        "docs": "/docs",
        "health": "/api/health"
    }
