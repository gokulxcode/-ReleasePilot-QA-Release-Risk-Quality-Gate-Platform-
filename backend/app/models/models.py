from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Boolean, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

# ----------------------------------------------------
# WORKHUB APPLICATION MODELS
# ----------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="EMPLOYEE", nullable=False)  # ADMIN, MANAGER, EMPLOYEE
    department = Column(String(100), default="Engineering")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    projects_owned = relationship("Project", back_populates="owner", cascade="all, delete-orphan")
    tasks_assigned = relationship("Task", back_populates="assignee")
    comments = relationship("Comment", back_populates="author")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), index=True, nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(50), default="ACTIVE")  # ACTIVE, PLANNING, COMPLETED, ARCHIVED
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    owner = relationship("User", back_populates="projects_owned")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), index=True, nullable=False)
    description = Column(Text, nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    assigned_to_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    priority = Column(String(50), default="MEDIUM")  # LOW, MEDIUM, HIGH, CRITICAL
    status = Column(String(50), default="TODO")      # TODO, IN_PROGRESS, DONE
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="tasks")
    assignee = relationship("User", back_populates="tasks_assigned")
    comments = relationship("Comment", back_populates="task", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)

    task = relationship("Task", back_populates="comments")
    author = relationship("User", back_populates="comments")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    type = Column(String(50), default="INFO")  # INFO, ALERT, TASK, SECURITY
    created_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="notifications")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    items_json = Column(Text, nullable=False)  # JSON array of items
    subtotal = Column(Float, nullable=False)
    tax = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    status = Column(String(50), default="PENDING")  # PENDING, PAID, FAILED, CANCELLED
    idempotency_key = Column(String(100), unique=True, index=True, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(50), default="SUCCESS")  # SUCCESS, FAILED, TIMEOUT
    transaction_id = Column(String(100), unique=True, index=True)
    provider = Column(String(50), default="MockGateway")
    created_at = Column(DateTime, default=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    request_id = Column(String(100), index=True, nullable=True)
    ip_address = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=utc_now)


# ----------------------------------------------------
# RELEASEPILOT QA PLATFORM MODELS
# ----------------------------------------------------

class Release(Base):
    __tablename__ = "releases"

    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(50), unique=True, index=True, nullable=False) # e.g. v2.3.0, v2.4.0, v2.5.0
    release_date = Column(String(50), nullable=False)
    environment = Column(String(50), default="STAGING")
    changed_components_json = Column(Text, nullable=False) # JSON array: ["AuthService", "PaymentAPI", ...]
    commit_summary = Column(Text, nullable=True)
    test_status = Column(String(50), default="PENDING")   # PASSED, FAILED, RUNNING, PENDING
    risk_score = Column(Integer, default=0)                # 0 - 100
    decision = Column(String(50), default="PENDING")      # SHIP, BLOCK, CONDITIONAL, PENDING
    created_at = Column(DateTime, default=utc_now)

    test_runs = relationship("TestRun", back_populates="release", cascade="all, delete-orphan")
    defects = relationship("Defect", back_populates="release")


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    test_id = Column(String(50), unique=True, index=True, nullable=False) # e.g. TC-AUTH-001
    title = Column(String(255), nullable=False)
    module = Column(String(100), index=True, nullable=False) # AUTH, RBAC, SEARCH, PROJECTS, TASKS, CART, PAYMENT, API, UI, SECURITY
    preconditions = Column(Text, nullable=True)
    steps = Column(Text, nullable=False)
    expected_result = Column(Text, nullable=False)
    priority = Column(String(50), default="HIGH") # LOW, MEDIUM, HIGH, CRITICAL
    test_type = Column(String(50), default="FUNCTIONAL") # FUNCTIONAL, REGRESSION, API, SECURITY, PERFORMANCE, UI, INTEGRATION, AUTHORIZATION
    automation_status = Column(String(50), default="AUTOMATED") # AUTOMATED, MANUAL
    tags = Column(String(255), default="core,smoke")
    created_at = Column(DateTime, default=utc_now)

    results = relationship("TestResult", back_populates="test_case")


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), unique=True, index=True, nullable=False) # e.g. RUN-2026-001
    release_id = Column(Integer, ForeignKey("releases.id"), nullable=False)
    triggered_by = Column(String(100), default="CI/CD Release Pipeline")
    status = Column(String(50), default="COMPLETED") # RUNNING, COMPLETED, FAILED, ABORTED
    total_tests = Column(Integer, default=0)
    passed = Column(Integer, default=0)
    failed = Column(Integer, default=0)
    blocked = Column(Integer, default=0)
    skipped = Column(Integer, default=0)
    duration_ms = Column(Integer, default=0)
    started_at = Column(DateTime, default=utc_now)
    completed_at = Column(DateTime, default=utc_now)
    environment = Column(String(50), default="STAGING")

    release = relationship("Release", back_populates="test_runs")
    results = relationship("TestResult", back_populates="test_run", cascade="all, delete-orphan")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("test_runs.id"), nullable=False)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False)
    status = Column(String(50), nullable=False) # PASS, FAIL, BLOCKED, SKIPPED
    duration_ms = Column(Integer, default=0)
    request_data = Column(Text, nullable=True)
    response_data = Column(Text, nullable=True)
    status_code = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    request_id = Column(String(100), index=True, nullable=True)
    stack_trace = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=utc_now)

    test_run = relationship("TestRun", back_populates="results")
    test_case = relationship("TestCase", back_populates="results")


class Defect(Base):
    __tablename__ = "defects"

    id = Column(Integer, primary_key=True, index=True)
    bug_id = Column(String(50), unique=True, index=True, nullable=False) # e.g. BUG-101
    title = Column(String(255), nullable=False)
    severity = Column(String(50), default="HIGH") # LOW, MEDIUM, HIGH, CRITICAL
    priority = Column(String(50), default="HIGH") # LOW, MEDIUM, HIGH, CRITICAL
    module = Column(String(100), nullable=False)
    environment = Column(String(50), default="STAGING")
    steps_to_reproduce = Column(Text, nullable=False)
    expected_result = Column(Text, nullable=False)
    actual_result = Column(Text, nullable=False)
    evidence_json = Column(Text, nullable=True)
    root_cause = Column(Text, nullable=True)
    status = Column(String(50), default="OPEN") # OPEN, IN_PROGRESS, FIXED, RETEST, CLOSED, REOPENED
    release_id = Column(Integer, ForeignKey("releases.id"), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    release = relationship("Release", back_populates="defects")


class TraceLog(Base):
    __tablename__ = "trace_logs"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String(100), unique=True, index=True, nullable=False) # e.g. REQ-2026-000182
    timestamp = Column(DateTime, default=utc_now)
    service = Column(String(100), default="WorkHub-API")
    endpoint = Column(String(255), nullable=False)
    method = Column(String(20), nullable=False)
    status_code = Column(Integer, nullable=False)
    duration_ms = Column(Float, default=0.0)
    client_ip = Column(String(100), nullable=True)
    request_body = Column(Text, nullable=True)
    response_body = Column(Text, nullable=True)
    logs_json = Column(Text, nullable=True) # JSON array of step-by-step logs
    sql_queries_json = Column(Text, nullable=True) # JSON array of queries executed
    error_message = Column(Text, nullable=True)
    release_id = Column(Integer, nullable=True)


class ChaosConfig(Base):
    __tablename__ = "chaos_configs"

    id = Column(Integer, primary_key=True, index=True)
    failure_key = Column(String(100), unique=True, index=True, nullable=False) # e.g. "auth_leak", "search_latency", "payment_500", "contract_mismatch", "cart_mismatch", "jwt_expire", "db_down", "timeout"
    is_active = Column(Boolean, default=False)
    latency_ms = Column(Integer, default=0)
    error_code = Column(Integer, default=500)
    config_json = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    release_id = Column(Integer, ForeignKey("releases.id"), nullable=False)
    risk_score = Column(Integer, nullable=False) # 0 - 100
    risk_level = Column(String(50), nullable=False) # LOW, MEDIUM, HIGH, CRITICAL
    factor_breakdown_json = Column(Text, nullable=False)
    recommendations_json = Column(Text, nullable=False)
    calculated_at = Column(DateTime, default=utc_now)


# ----------------------------------------------------
# TARGET APPLICATIONS & BLACK-BOX QA SCANNER MODELS
# ----------------------------------------------------

class TargetApplication(Base):
    __tablename__ = "target_applications"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), index=True, nullable=False)
    url = Column(String(1024), nullable=False)
    environment = Column(String(50), default="STAGING") # STAGING, PRODUCTION, DEV, QA
    description = Column(Text, nullable=True)
    auth_type = Column(String(50), default="NONE") # NONE, BASIC, BEARER
    auth_config_json = Column(Text, nullable=True) # encrypted/safe config if any
    status = Column(String(50), default="ACTIVE") # ACTIVE, UNREACHABLE, SCANNING, COMPLETED, FAILED
    last_scan_at = Column(DateTime, nullable=True)
    last_risk_score = Column(Integer, default=0)
    last_risk_level = Column(String(50), default="LOW")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    scans = relationship("QAScan", back_populates="target", cascade="all, delete-orphan")


class QAScan(Base):
    __tablename__ = "qa_scans"

    id = Column(Integer, primary_key=True, index=True)
    target_id = Column(Integer, ForeignKey("target_applications.id"), nullable=False)
    scan_code = Column(String(100), unique=True, index=True, nullable=False) # e.g. SCAN-1001
    started_at = Column(DateTime, default=utc_now)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, default=0)
    status = Column(String(50), default="RUNNING") # RUNNING, COMPLETED, FAILED, CANCELLED
    risk_score = Column(Integer, default=0) # 0 - 100
    risk_level = Column(String(50), default="LOW") # LOW, MEDIUM, HIGH, CRITICAL
    quality_gate_decision = Column(String(50), default="SAFE TO REVIEW") # SAFE TO REVIEW, CONDITIONAL, BLOCK
    total_checks = Column(Integer, default=0)
    passed_checks = Column(Integer, default=0)
    warning_checks = Column(Integer, default=0)
    failed_checks = Column(Integer, default=0)
    critical_checks = Column(Integer, default=0)
    summary_json = Column(Text, nullable=True) # JSON with category weights, discovered elements, stage stats
    suggested_tests_json = Column(Text, nullable=True) # JSON array of auto-discovered test cases
    ai_summary = Column(Text, nullable=True) # Optional Gemini AI executive summary
    created_at = Column(DateTime, default=utc_now)

    target = relationship("TargetApplication", back_populates="scans")
    findings = relationship("QAFinding", back_populates="scan", cascade="all, delete-orphan")


class QAFinding(Base):
    __tablename__ = "qa_findings"

    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(Integer, ForeignKey("qa_scans.id"), nullable=False)
    category = Column(String(100), index=True, nullable=False) # AVAILABILITY, PERFORMANCE, BROWSER_ERRORS, NETWORK, BROKEN_LINKS, RESOURCES, SECURITY_HEADERS, ACCESSIBILITY, PAGE_STRUCTURE
    severity = Column(String(50), default="INFO") # PASS, INFO, WARNING, HIGH, CRITICAL
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    evidence = Column(Text, nullable=True)
    expected = Column(Text, nullable=True)
    actual = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    status = Column(String(50), default="OPEN") # OPEN, RESOLVED, CONVERTED_TO_DEFECT
    defect_id = Column(String(50), nullable=True) # e.g. BUG-105 if converted
    created_at = Column(DateTime, default=utc_now)

    scan = relationship("QAScan", back_populates="findings")
