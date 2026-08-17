import json
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from backend.app.core.database import engine, Base, SessionLocal
from backend.app.core.security import get_password_hash
from backend.app.models.models import (
    User, Project, Task, Comment, Notification,
    Release, TestCase, TestRun, TestResult, Defect, TraceLog, ChaosConfig, RiskAssessment,
    TargetApplication, QAScan, QAFinding
)

def init_db_and_seed():
    # Create all tables
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Check if already seeded base data
    if db.query(User).count() == 0:
        seed_core_workhub_data(db)

    # Ensure Target Applications are seeded
    if db.query(TargetApplication).count() == 0:
        seed_target_applications(db)

    db.close()
    print("[ReleasePilot Seed] Database initialization and seeding check completed!")

def seed_target_applications(db: Session):
    print("[ReleasePilot Seed] Seeding demo target applications and historical black-box scans...")
    
    # 1. Target: Public Cloud Staging (Example Application)
    t1 = TargetApplication(
        name="Example eCommerce Web Store",
        url="https://example.com",
        environment="STAGING",
        description="Public eCommerce storefront application for black-box QA discovery and availability monitoring.",
        auth_type="NONE",
        status="COMPLETED",
        last_scan_at=datetime.now(timezone.utc) - timedelta(minutes=15),
        last_risk_score=24,
        last_risk_level="LOW"
    )

    # 2. Target: WorkHub Staging Gateway (Simulated External Probe)
    t2 = TargetApplication(
        name="FinTech Payments Microservice",
        url="https://httpbin.org/status/200",
        environment="QA",
        description="Payment gateway endpoint for continuous automated contract and uptime probing.",
        auth_type="NONE",
        status="COMPLETED",
        last_scan_at=datetime.now(timezone.utc) - timedelta(hours=2),
        last_risk_score=18,
        last_risk_level="LOW"
    )

    db.add_all([t1, t2])
    db.commit()
    db.refresh(t1)
    db.refresh(t2)

    # 3. Seed Sample Completed QA Scan for Target 1
    scan1 = QAScan(
        target_id=t1.id,
        scan_code="SCAN-1001",
        started_at=datetime.now(timezone.utc) - timedelta(minutes=16),
        completed_at=datetime.now(timezone.utc) - timedelta(minutes=15),
        duration_ms=1420,
        status="COMPLETED",
        risk_score=24,
        risk_level="LOW",
        quality_gate_decision="SAFE TO REVIEW",
        total_checks=12,
        passed_checks=9,
        warning_checks=3,
        failed_checks=0,
        critical_checks=0,
        ai_summary="🤖 AI Release Executive Summary: The target application demonstrates stable HTTP availability (200 OK) with sub-1500ms response latency. Quality Gate status is SAFE TO REVIEW with recommendations to configure Strict-Transport-Security (HSTS) and X-Frame-Options clickjacking protection.",
        summary_json=json.dumps({
            "status_code": 200,
            "browser_executed": True,
            "dom_analysis": {
                "page_title": "Example Domain",
                "element_counts": {
                    "links": 1, "buttons": 0, "forms": 0, "inputs": 0,
                    "images": 0, "h1_headings": 1, "h2_headings": 0
                }
            },
            "factors": [
                {"name": "Availability & HTTP Status", "weight": 25, "score": 0, "description": "HTTP 200 (Online)", "status": "NORMAL"},
                {"name": "Page Performance & TTFB", "weight": 15, "score": 0, "description": "Peak latency 380ms (SLA < 2000ms)", "status": "NORMAL"},
                {"name": "Browser JavaScript Stability", "weight": 20, "score": 0, "description": "0 runtime console errors", "status": "NORMAL"},
                {"name": "Network & API Request Health", "weight": 15, "score": 0, "description": "0 failed network calls", "status": "NORMAL"},
                {"name": "Static Resource Integrity", "weight": 10, "score": 0, "description": "0 broken static resources", "status": "NORMAL"},
                {"name": "Security Headers Baseline", "weight": 10, "score": 7, "description": "Missing HSTS and X-Frame-Options", "status": "WARNING"},
                {"name": "Basic Accessibility Signals", "weight": 5, "score": 3, "description": "Missing viewport meta tag", "status": "WARNING"}
            ],
            "recommendations": [
                "SAFE TO REVIEW: All automated black-box QA checks satisfied with low release risk score (24/100).",
                "Configure missing HTTP security headers (HSTS, X-Frame-Options) before production deployment.",
                "Ensure mobile responsive viewport meta tag is added to page head."
            ]
        }),
        suggested_tests_json=json.dumps([
            {
                "test_id": "TC-AUTO-001",
                "title": "Verify Page Accessibility and Title Rendering ('Example Domain')",
                "module": "PAGE_LOAD",
                "test_type": "UI",
                "priority": "CRITICAL",
                "preconditions": "Target URL 'https://example.com' is reachable.",
                "steps": "1. Navigate to 'https://example.com'\n2. Wait for DOM content to finish loading\n3. Verify HTTP status is 200 OK\n4. Verify window.document.title matches 'Example Domain'",
                "expected_result": "Page renders cleanly within 2000ms with expected title and zero fatal JS exceptions.",
                "tags": "smoke,automated,discovery"
            },
            {
                "test_id": "TC-AUTO-002",
                "title": "Navigation Links Integrity (1 Discovered Link)",
                "module": "NAVIGATION",
                "test_type": "REGRESSION",
                "priority": "MEDIUM",
                "preconditions": "Homepage loaded.",
                "steps": "1. Inspect anchor link 'More information...'\n2. Click navigation link\n3. Assert target resolves without 404/500 error",
                "expected_result": "Link navigates to valid documentation page successfully.",
                "tags": "regression,navigation"
            }
        ])
    )
    db.add(scan1)
    db.commit()
    db.refresh(scan1)

    # Findings for Scan 1
    f1 = QAFinding(
        scan_id=scan1.id,
        category="AVAILABILITY",
        severity="PASS",
        title="HTTP Availability Check Passed (HTTP 200 OK)",
        description="Target application is online and returned HTTP 200 OK in 380ms.",
        evidence="HTTP 200 in 380ms",
        expected="HTTP 200 OK",
        actual="HTTP 200",
        recommendation="Target is operational."
    )
    f2 = QAFinding(
        scan_id=scan1.id,
        category="PERFORMANCE",
        severity="PASS",
        title="Initial Response Latency Within SLA (380ms)",
        description="Initial HTML response received in 380ms (Target SLA < 2000ms).",
        evidence="380ms TTFB",
        expected="< 2000ms",
        actual="380ms",
        recommendation="Performance is healthy."
    )
    f3 = QAFinding(
        scan_id=scan1.id,
        category="SECURITY_HEADERS",
        severity="WARNING",
        title="Missing Strict-Transport-Security (HSTS)",
        description="The target does not declare HSTS on HTTPS. Clients may initially attempt unencrypted HTTP connections.",
        evidence="Strict-Transport-Security header not present",
        expected="Strict-Transport-Security: max-age=31536000; includeSubDomains",
        actual="Header missing",
        recommendation="Configure Strict-Transport-Security with a minimum max-age of 1 year on your reverse proxy."
    )
    f4 = QAFinding(
        scan_id=scan1.id,
        category="SECURITY_HEADERS",
        severity="WARNING",
        title="Clickjacking Protection Incomplete",
        description="Neither X-Frame-Options nor CSP frame-ancestors is configured to prevent iframe embedding.",
        evidence="X-Frame-Options missing",
        expected="X-Frame-Options: SAMEORIGIN",
        actual="No framing restrictions declared",
        recommendation="Set 'X-Frame-Options: SAMEORIGIN' to prevent UI redressing / clickjacking."
    )
    f5 = QAFinding(
        scan_id=scan1.id,
        category="PAGE_STRUCTURE",
        severity="PASS",
        title="Optimal H1 Heading Structure (1 H1)",
        description="Found exactly 1 primary heading: 'Example Domain'.",
        evidence="<h1>Example Domain</h1>",
        expected="1 primary <h1> per document",
        actual="1 <h1> found",
        recommendation="Heading hierarchy is well structured."
    )
    f6 = QAFinding(
        scan_id=scan1.id,
        category="BROWSER_ERRORS",
        severity="PASS",
        title="Clean Browser Console (0 JavaScript Errors)",
        description="Zero JavaScript console errors or uncaught runtime exceptions observed.",
        evidence="0 console.error logs recorded",
        expected="0 runtime console errors",
        actual="0 runtime console errors",
        recommendation="Client-side script stability is confirmed."
    )

    db.add_all([f1, f2, f3, f4, f5, f6])
    db.commit()

def seed_core_workhub_data(db: Session):
    print("[ReleasePilot Seed] Seeding core WorkHub & ReleasePilot datasets...")
    admin_user = User(
        email="admin@workhub.com",
        hashed_password=get_password_hash("admin123"),
        full_name="Alex Rivera (Lead Admin)",
        role="ADMIN",
        department="Platform Engineering",
        is_active=True
    )
    manager_user = User(
        email="manager@workhub.com",
        hashed_password=get_password_hash("manager123"),
        full_name="Sarah Chen (Engineering Manager)",
        role="MANAGER",
        department="Product QA & Delivery",
        is_active=True
    )
    employee_user = User(
        email="employee@workhub.com",
        hashed_password=get_password_hash("employee123"),
        full_name="Gokul Sharma (Software QA Engineer)",
        role="EMPLOYEE",
        department="Core Engineering",
        is_active=True
    )
    db.add_all([admin_user, manager_user, employee_user])
    db.commit()
    db.refresh(admin_user)
    db.refresh(manager_user)
    db.refresh(employee_user)

    # 2. Seed Projects
    p1 = Project(
        name="Project Apollo (Cloud Migration)",
        description="Enterprise migration to multi-region cloud cluster with zero-downtime SLA.",
        owner_id=manager_user.id,
        status="ACTIVE"
    )
    p2 = Project(
        name="Payment Gateway v2 Integration",
        description="Modern checkout pipeline supporting idempotency tokens and instant webhook reconciliation.",
        owner_id=admin_user.id,
        status="ACTIVE"
    )
    p3 = Project(
        name="Enterprise Security Audit 2026",
        description="Comprehensive RBAC permission boundary hardening and penetration testing.",
        owner_id=manager_user.id,
        status="ACTIVE"
    )
    db.add_all([p1, p2, p3])
    db.commit()
    db.refresh(p1)
    db.refresh(p2)
    db.refresh(p3)

    # 3. Seed Tasks
    t1 = Task(
        title="Implement JWT Token Expiry Interceptor",
        description="Enforce strict 24h JWT lifecycle with automated refresh rotation.",
        project_id=p1.id,
        assigned_to_id=employee_user.id,
        priority="HIGH",
        status="IN_PROGRESS"
    )
    t2 = Task(
        title="Audit RBAC Endpoints for Admin Privilege Leakage",
        description="Validate that non-admin callers receive HTTP 403 when requesting /api/admin/users.",
        project_id=p3.id,
        assigned_to_id=employee_user.id,
        priority="CRITICAL",
        status="TODO"
    )
    t3 = Task(
        title="Add Composite Index to Search Table",
        description="Ensure global search query completes within 500ms SLA across all entity rows.",
        project_id=p1.id,
        assigned_to_id=manager_user.id,
        priority="HIGH",
        status="TODO"
    )
    t4 = Task(
        title="Validate Cart Calculation & Idempotency",
        description="Prevent arithmetic surcharge glitches and verify duplicate checkout token rejection.",
        project_id=p2.id,
        assigned_to_id=employee_user.id,
        priority="HIGH",
        status="DONE"
    )
    db.add_all([t1, t2, t3, t4])
    db.commit()
    db.refresh(t1)
    db.refresh(t2)
    db.refresh(t4)

    # 4. Seed Comments
    c1 = Comment(
        task_id=t1.id,
        author_id=manager_user.id,
        content="Please ensure expired tokens return HTTP 401 with standard error code 'TOKEN_EXPIRED'."
    )
    c2 = Comment(
        task_id=t2.id,
        author_id=admin_user.id,
        content="Critical priority: We saw a simulated permission bypass in Staging v2.4.0."
    )
    db.add_all([c1, c2])

    # 5. Seed Notifications
    n1 = Notification(
        user_id=employee_user.id,
        title="Task Assigned: Audit RBAC Endpoints",
        message="You were assigned task #2 in Enterprise Security Audit 2026",
        is_read=False,
        type="TASK"
    )
    n2 = Notification(
        user_id=manager_user.id,
        title="Release v2.4.0 Blocked by Quality Gate",
        message="Quality Gate triggered automated release block due to critical RBAC regression.",
        is_read=False,
        type="ALERT"
    )
    db.add_all([n1, n2])
    db.commit()

    # 6. Seed Releases (v2.3.0 SAFE, v2.4.0 BLOCKED, v2.5.0 SAFE)
    r_v23 = Release(
        version="v2.3.0",
        release_date="2026-08-01",
        environment="PRODUCTION",
        changed_components_json=json.dumps(["ProjectTaskService", "NotificationEngine"]),
        commit_summary="Feature: Added task assignments and live notifications feed.",
        test_status="PASSED",
        risk_score=14,
        decision="SHIP"
    )
    r_v24 = Release(
        version="v2.4.0",
        release_date="2026-08-16",
        environment="STAGING",
        changed_components_json=json.dumps(["AuthMiddleware", "PaymentAPI", "CartService", "SearchService"]),
        commit_summary="Refactor: Migrated auth interceptors and updated checkout payment pipeline.",
        test_status="FAILED",
        risk_score=87,
        decision="BLOCK"
    )
    r_v25 = Release(
        version="v2.5.0",
        release_date="2026-08-20",
        environment="STAGING",
        changed_components_json=json.dumps(["ProjectTaskService", "DashboardService"]),
        commit_summary="Hotfix: Restored RBAC role guard, added database index, and aligned API schema contract.",
        test_status="PASSED",
        risk_score=8,
        decision="SHIP"
    )
    db.add_all([r_v23, r_v24, r_v25])
    db.commit()
    db.refresh(r_v23)
    db.refresh(r_v24)
    db.refresh(r_v25)

    # 7. Seed 75+ Golden Test Cases
    raw_test_cases = [
        # AUTH (1-8)
        ("TC-AUTH-001", "Valid Employee Login with Credentials", "AUTH", "Registered employee", "1. POST /api/auth/login with valid email and password\n2. Inspect response token", "HTTP 200 with valid JWT access token and user metadata", "CRITICAL", "API"),
        ("TC-AUTH-002", "Valid Administrator Login", "AUTH", "Admin user in DB", "1. POST /api/auth/login with admin email\n2. Verify role in payload", "HTTP 200 with role='ADMIN'", "CRITICAL", "API"),
        ("TC-AUTH-003", "Valid Manager Login", "AUTH", "Manager user in DB", "1. POST /api/auth/login with manager email\n2. Verify role in payload", "HTTP 200 with role='MANAGER'", "HIGH", "API"),
        ("TC-AUTH-004", "Reject Login with Invalid Password", "AUTH", "Registered user", "1. POST /api/auth/login with incorrect password", "HTTP 401 with code 'INVALID_CREDENTIALS'", "CRITICAL", "SECURITY"),
        ("TC-AUTH-005", "Reject Login with Unknown Email", "AUTH", "None", "1. POST /api/auth/login with nonexistent email", "HTTP 401 with code 'USER_NOT_FOUND'", "HIGH", "SECURITY"),
        ("TC-AUTH-006", "Reject Login with Empty Email", "AUTH", "None", "1. POST /api/auth/login with empty email string", "HTTP 400 with code 'EMPTY_EMAIL'", "HIGH", "NEGATIVE"),
        ("TC-AUTH-007", "Reject Login with Empty Password", "AUTH", "None", "1. POST /api/auth/login with empty password string", "HTTP 400 with code 'EMPTY_PASSWORD'", "HIGH", "NEGATIVE"),
        ("TC-AUTH-008", "Reject Login with Malformed Email Format", "AUTH", "None", "1. POST /api/auth/login with email 'invalid-email-format'", "HTTP 400 with code 'INVALID_EMAIL_FORMAT'", "MEDIUM", "NEGATIVE"),

        # RBAC (9-18)
        ("TC-RBAC-001", "Admin full access to all system APIs", "RBAC", "Admin token", "1. GET /api/admin/users with ADMIN token", "HTTP 200 OK with full user list", "CRITICAL", "AUTHORIZATION"),
        ("TC-RBAC-002", "Employee blocked from /api/admin/users", "RBAC", "Employee token", "1. GET /api/admin/users with EMPLOYEE token", "HTTP 403 Forbidden with code 'AUTHORIZATION_FAILED'", "CRITICAL", "AUTHORIZATION"),
        ("TC-RBAC-003", "Manager blocked from deleting projects", "RBAC", "Manager token", "1. DELETE /api/projects/1 with MANAGER token", "HTTP 403 Forbidden (Only ADMIN allowed)", "CRITICAL", "AUTHORIZATION"),
        ("TC-RBAC-004", "Employee blocked from creating projects", "RBAC", "Employee token", "1. POST /api/projects with EMPLOYEE token", "HTTP 403 Forbidden", "HIGH", "AUTHORIZATION"),
        ("TC-RBAC-005", "Manager permitted to create projects", "RBAC", "Manager token", "1. POST /api/projects with MANAGER token", "HTTP 201 Created", "HIGH", "AUTHORIZATION"),
        ("TC-RBAC-006", "Employee permitted to read permitted projects", "RBAC", "Employee token", "1. GET /api/projects with EMPLOYEE token", "HTTP 200 OK with project list", "HIGH", "AUTHORIZATION"),
        ("TC-RBAC-007", "Employee permitted to create task in project", "RBAC", "Employee token", "1. POST /api/tasks with EMPLOYEE token", "HTTP 201 Created", "HIGH", "AUTHORIZATION"),
        ("TC-RBAC-008", "Manager blocked from /api/admin/users", "RBAC", "Manager token", "1. GET /api/admin/users with MANAGER token", "HTTP 403 Forbidden", "CRITICAL", "AUTHORIZATION"),
        ("TC-RBAC-009", "Admin permitted to view system telemetry stats", "RBAC", "Admin token", "1. GET /api/admin/system-stats with ADMIN token", "HTTP 200 OK", "HIGH", "AUTHORIZATION"),
        ("TC-RBAC-010", "Employee blocked from system telemetry stats", "RBAC", "Employee token", "1. GET /api/admin/system-stats with EMPLOYEE token", "HTTP 403 Forbidden", "HIGH", "AUTHORIZATION"),

        # PROJECTS (19-26)
        ("TC-PROJ-001", "List projects with valid auth token", "PROJECTS", "Active user", "1. GET /api/projects", "HTTP 200 OK with array of projects", "HIGH", "API"),
        ("TC-PROJ-002", "Get project by ID", "PROJECTS", "Project 1 exists", "1. GET /api/projects/1", "HTTP 200 OK with project object", "HIGH", "API"),
        ("TC-PROJ-003", "Get non-existent project returns 404", "PROJECTS", "None", "1. GET /api/projects/99999", "HTTP 404 Not Found with 'PROJECT_NOT_FOUND'", "HIGH", "NEGATIVE"),
        ("TC-PROJ-004", "Create project with valid title and description", "PROJECTS", "Manager token", "1. POST /api/projects with name='New Initiative'", "HTTP 201 Created with new ID", "HIGH", "FUNCTIONAL"),
        ("TC-PROJ-005", "Reject create project with empty name", "PROJECTS", "Manager token", "1. POST /api/projects with name=''", "HTTP 400 Bad Request with 'INVALID_NAME'", "HIGH", "NEGATIVE"),
        ("TC-PROJ-006", "Update project details", "PROJECTS", "Manager token", "1. PUT /api/projects/1 with updated description", "HTTP 200 OK with updated attributes", "MEDIUM", "FUNCTIONAL"),
        ("TC-PROJ-007", "Delete project by admin", "PROJECTS", "Admin token", "1. DELETE /api/projects/2", "HTTP 204 No Content", "HIGH", "FUNCTIONAL"),
        ("TC-PROJ-008", "Reject delete non-existent project", "PROJECTS", "Admin token", "1. DELETE /api/projects/99999", "HTTP 404 Not Found", "MEDIUM", "NEGATIVE"),

        # TASKS (27-36)
        ("TC-TASK-001", "List tasks in project", "TASKS", "Tasks exist", "1. GET /api/tasks?project_id=1", "HTTP 200 OK with task list", "HIGH", "API"),
        ("TC-TASK-002", "Filter tasks by status TODO", "TASKS", "Tasks exist", "1. GET /api/tasks?status=TODO", "HTTP 200 OK filtered to TODO status", "HIGH", "FUNCTIONAL"),
        ("TC-TASK-003", "Get task by valid ID", "TASKS", "Task 1 exists", "1. GET /api/tasks/1", "HTTP 200 OK with task details", "HIGH", "API"),
        ("TC-TASK-004", "Get non-existent task returns 404", "TASKS", "None", "1. GET /api/tasks/99999", "HTTP 404 Not Found", "HIGH", "NEGATIVE"),
        ("TC-TASK-005", "Create task with valid project ID", "TASKS", "Project 1 exists", "1. POST /api/tasks with valid fields", "HTTP 201 Created and notification emitted", "HIGH", "FUNCTIONAL"),
        ("TC-TASK-006", "Reject create task with invalid project ID", "TASKS", "None", "1. POST /api/tasks with project_id=99999", "HTTP 400 Bad Request (Foreign key constraint)", "CRITICAL", "API"),
        ("TC-TASK-007", "Reject create task with empty title", "TASKS", "Project exists", "1. POST /api/tasks with title=''", "HTTP 400 Bad Request with 'INVALID_TITLE'", "HIGH", "NEGATIVE"),
        ("TC-TASK-008", "Update task status to DONE", "TASKS", "Task exists", "1. PUT /api/tasks/1 with status='DONE'", "HTTP 200 OK with status='DONE'", "HIGH", "FUNCTIONAL"),
        ("TC-TASK-009", "Update task priority to CRITICAL", "TASKS", "Task exists", "1. PUT /api/tasks/1 with priority='CRITICAL'", "HTTP 200 OK with priority='CRITICAL'", "MEDIUM", "FUNCTIONAL"),
        ("TC-TASK-010", "Delete task by authorized user", "TASKS", "Task exists", "1. DELETE /api/tasks/1", "HTTP 204 No Content", "HIGH", "FUNCTIONAL"),

        # COMMENTS (37-42)
        ("TC-COMM-001", "Add valid comment to task", "COMMENTS", "Task 1 exists", "1. POST /api/tasks/1/comments with content='LGTM'", "HTTP 201 Created with author name", "HIGH", "FUNCTIONAL"),
        ("TC-COMM-002", "List comments for task", "COMMENTS", "Comments exist", "1. GET /api/tasks/1/comments", "HTTP 200 OK with ordered comment list", "HIGH", "API"),
        ("TC-COMM-003", "Reject empty comment", "COMMENTS", "Task exists", "1. POST /api/tasks/1/comments with content=''", "HTTP 400 Bad Request with 'EMPTY_COMMENT'", "HIGH", "NEGATIVE"),
        ("TC-COMM-004", "Reject excessively long comment (>2000 chars)", "COMMENTS", "Task exists", "1. POST /api/tasks/1/comments with 2500 chars", "HTTP 400 Bad Request with 'COMMENT_TOO_LONG'", "MEDIUM", "BOUNDARY"),
        ("TC-COMM-005", "Prevent duplicate comment flood within 5s", "COMMENTS", "Task exists", "1. Submit identical comment twice in 1 second", "HTTP 409 Conflict with 'DUPLICATE_SUBMISSION'", "HIGH", "INTEGRATION"),
        ("TC-COMM-006", "Reject comment on deleted/non-existent task", "COMMENTS", "None", "1. POST /api/tasks/99999/comments", "HTTP 404 Not Found with 'TASK_NOT_FOUND'", "HIGH", "NEGATIVE"),

        # SEARCH (43-48)
        ("TC-SRCH-001", "Global search with matching term", "SEARCH", "Entities in DB", "1. GET /api/search?q=Apollo", "HTTP 200 OK with matching project items", "HIGH", "FUNCTIONAL"),
        ("TC-SRCH-002", "Global search case-insensitive matching", "SEARCH", "Entities in DB", "1. GET /api/search?q=apollo", "HTTP 200 OK matching case-insensitively", "HIGH", "FUNCTIONAL"),
        ("TC-SRCH-003", "Reject empty search query parameter", "SEARCH", "None", "1. GET /api/search?q=", "HTTP 400 Bad Request with 'EMPTY_SEARCH_QUERY'", "HIGH", "NEGATIVE"),
        ("TC-SRCH-004", "Search with zero results returns empty array", "SEARCH", "None", "1. GET /api/search?q=nonexistentqueryxyz", "HTTP 200 OK with total_results=0 and []", "MEDIUM", "FUNCTIONAL"),
        ("TC-SRCH-005", "Search response latency adheres to SLA (<500ms)", "SEARCH", "Database indexed", "1. Measure response time on GET /api/search?q=deployment", "Response latency < 500ms (P95 SLA adherence)", "CRITICAL", "PERFORMANCE"),
        ("TC-SRCH-006", "Search multi-entity across Projects, Tasks, Users", "SEARCH", "Entities in DB", "1. GET /api/search?q=cloud", "HTTP 200 OK with grouped entity types", "MEDIUM", "FUNCTIONAL"),

        # CART & PAYMENTS (49-58)
        ("TC-CART-001", "Calculate cart total for multiple line items", "CART", "Items selected", "1. POST /api/payments/calculate-cart with 3 items (100, 200, 300)", "HTTP 200 OK with subtotal=600, total=600", "CRITICAL", "FUNCTIONAL"),
        ("TC-CART-002", "Cart calculation handles single item", "CART", "Items selected", "1. POST /api/payments/calculate-cart with 1 item (price: 50, qty: 2)", "HTTP 200 OK with total=100", "HIGH", "FUNCTIONAL"),
        ("TC-CART-003", "Reject empty cart calculation", "CART", "None", "1. POST /api/payments/calculate-cart with empty array", "HTTP 200 with total=0", "MEDIUM", "BOUNDARY"),
        ("TC-PAY-001", "Successful checkout order and payment charge", "PAYMENT", "Cart items ready", "1. POST /api/payments/checkout with valid items", "HTTP 200 OK with status='PAID' and transaction ID", "CRITICAL", "FUNCTIONAL"),
        ("TC-PAY-002", "Idempotency replay does not double charge", "PAYMENT", "Same idempotency token", "1. POST /api/payments/checkout twice with token 'IDEMP-TEST-99'", "Second response returns idempotent_replay=True, 1 order", "CRITICAL", "INTEGRATION"),
        ("TC-PAY-003", "Reject checkout with empty cart items", "PAYMENT", "None", "1. POST /api/payments/checkout with items=[]", "HTTP 400 Bad Request with 'EMPTY_CART'", "HIGH", "NEGATIVE"),
        ("TC-PAY-004", "Payment gateway transaction rollback on error", "PAYMENT", "Staging environment", "1. Simulate payment failure\n2. Check order ledger state", "Order marked FAILED or rolled back cleanly", "CRITICAL", "API"),
        ("TC-PAY-005", "Webhook simulation updates order status", "PAYMENT", "Pending order", "1. Dispatch payment webhook event", "Order updated to CONFIRMED status", "HIGH", "INTEGRATION"),
        ("TC-PAY-006", "Payment processing adheres to <1000ms SLA", "PAYMENT", "Gateway online", "1. Benchmark checkout latency", "Total execution time < 1000ms", "HIGH", "PERFORMANCE"),

        # API & CONTRACT (59-67)
        ("TC-CONT-001", "Dashboard summary API schema contract validation", "CONTRACT", "Auth token", "1. GET /api/dashboard/summary\n2. Validate against schema v2.3", "Response contains mandatory 'userId', 'open_tasks', 'total_projects'", "CRITICAL", "API"),
        ("TC-API-001", "GET /api/users/me returns authenticated profile", "API", "Auth token", "1. GET /api/users/me", "HTTP 200 OK with matching user id and role", "HIGH", "API"),
        ("TC-API-002", "Unauthenticated request returns HTTP 401", "API", "No token", "1. GET /api/projects without Authorization header", "HTTP 401 Unauthorized with 'MISSING_TOKEN'", "CRITICAL", "SECURITY"),
        ("TC-API-003", "Invalid Bearer token returns HTTP 401", "API", "Garbage token", "1. GET /api/projects with header 'Bearer invalidtoken123'", "HTTP 401 Unauthorized with 'INVALID_TOKEN'", "CRITICAL", "SECURITY"),
        ("TC-API-004", "Request correlation ID (X-Request-ID) present in headers", "API", "Any request", "1. Send GET /api/projects\n2. Inspect response headers", "Header 'X-Request-ID' present with format 'REQ-YYYY-XXXXXX'", "HIGH", "INTEGRATION"),
        ("TC-API-005", "Response timing header (X-Response-Time-Ms) present", "API", "Any request", "1. Send GET /api/search?q=test\n2. Inspect headers", "Header 'X-Response-Time-Ms' contains numeric float latency", "MEDIUM", "INTEGRATION"),
        ("TC-API-006", "CORS headers allow specified origins", "API", "Cross-origin request", "1. Send OPTIONS preflight with Origin header", "HTTP 200 with Access-Control-Allow-Origin", "HIGH", "SECURITY"),
        ("TC-API-007", "Structured error response contract format", "API", "Any error route", "1. Trigger HTTP 400/404/403\n2. Inspect JSON body", "Response body contains standard format: {\"detail\": {\"code\": ..., \"message\": ...}}", "HIGH", "API"),
        ("TC-API-008", "System health check endpoint returns 200", "API", "None", "1. GET /api/observability/metrics", "HTTP 200 OK with operational telemetry", "MEDIUM", "API"),

        # SECURITY & PERFORMANCE (68-75)
        ("TC-SEC-001", "SQL Injection prevention on search endpoint", "SECURITY", "None", "1. GET /api/search?q=' OR 1=1; DROP TABLE users;--", "HTTP 200 or 400 with parameterized query, zero table data leaked", "CRITICAL", "SECURITY"),
        ("TC-SEC-002", "XSS payload sanitization in comments", "SECURITY", "None", "1. POST comment with '<script>alert(1)</script>'", "Payload safely stored as escaped text, no script execution", "CRITICAL", "SECURITY"),
        ("TC-SEC-003", "Password hashing uses salted bcrypt", "SECURITY", "None", "1. Inspect users table password hash", "Hash starts with '$2b$' / bcrypt salt pattern, plaintext never stored", "CRITICAL", "SECURITY"),
        ("TC-SEC-004", "JWT signature tampering rejection", "SECURITY", "Tampered token", "1. Alter JWT payload signature and send request", "HTTP 401 Unauthorized rejection", "CRITICAL", "SECURITY"),
        ("TC-PERF-001", "API latency under 200ms for project listings", "PERFORMANCE", "100 projects in DB", "1. Measure latency on GET /api/projects", "Response time <= 200ms", "HIGH", "PERFORMANCE"),
        ("TC-PERF-002", "Task Kanban query latency under 150ms", "PERFORMANCE", "500 tasks in DB", "1. Measure latency on GET /api/tasks", "Response time <= 150ms", "HIGH", "PERFORMANCE"),
        ("TC-UI-001", "Cross-browser Playwright automation (Chromium)", "UI", "Web app running", "1. Launch Chromium, login as employee, create task, verify UI", "Task appears in Kanban board with status TODO", "HIGH", "UI"),
        ("TC-UI-002", "Cross-browser Playwright automation (Firefox)", "UI", "Web app running", "1. Launch Firefox, perform search, verify results card", "Search results card renders properly without visual overflow", "HIGH", "UI"),
        ("TC-UI-003", "Mobile responsive viewport layout verification", "UI", "Mobile viewport (375x667)", "1. Set viewport to 375x667, inspect navigation and forms", "Navigation collapses into responsive drawer, zero horizontal scroll", "HIGH", "UI")
    ]

    saved_tcs = []
    for tid, title, module, prec, steps, exp, prio, ttype in raw_test_cases:
        tc = TestCase(
            test_id=tid,
            title=title,
            module=module,
            preconditions=prec,
            steps=steps,
            expected_result=exp,
            priority=prio,
            test_type=ttype,
            automation_status="AUTOMATED",
            tags="golden,regression"
        )
        db.add(tc)
        saved_tcs.append(tc)

    db.commit()

    # 8. Seed Pre-recorded Test Runs
    # Run 1: v2.3.0 Passed Run
    run_v23 = TestRun(
        run_id="RUN-20260801-V230",
        release_id=r_v23.id,
        triggered_by="CI/CD Release Pipeline",
        status="COMPLETED",
        total_tests=75,
        passed=75,
        failed=0,
        blocked=0,
        skipped=0,
        duration_ms=4200,
        started_at=datetime.now(timezone.utc) - timedelta(days=15),
        completed_at=datetime.now(timezone.utc) - timedelta(days=15) + timedelta(seconds=4),
        environment="PRODUCTION"
    )
    # Run 2: v2.4.0 Blocked Run (with realistic failures)
    run_v24 = TestRun(
        run_id="RUN-20260816-V240",
        release_id=r_v24.id,
        triggered_by="Autonomous QA Gate Engine",
        status="FAILED",
        total_tests=75,
        passed=66,
        failed=9,
        blocked=0,
        skipped=0,
        duration_ms=8950,
        started_at=datetime.now(timezone.utc) - timedelta(hours=2),
        completed_at=datetime.now(timezone.utc) - timedelta(hours=2) + timedelta(seconds=9),
        environment="STAGING"
    )
    db.add_all([run_v23, run_v24])
    db.commit()
    db.refresh(run_v23)
    db.refresh(run_v24)

    # 9. Seed Defects for v2.4.0
    d1 = Defect(
        bug_id="BUG-101",
        title="Critical Security Leak: Employee role permitted access to Admin User Directory",
        severity="CRITICAL",
        priority="CRITICAL",
        module="RBAC",
        environment="STAGING",
        steps_to_reproduce="1. Login as employee@workhub.com\n2. Send GET request to /api/admin/users\n3. Observe HTTP status code",
        expected_result="HTTP 403 Forbidden with code 'AUTHORIZATION_FAILED'",
        actual_result="HTTP 200 OK returning full list of system users and sensitive emails",
        evidence_json=json.dumps({"request_id": "REQ-2026-000182", "status_code": 200, "role": "EMPLOYEE"}),
        root_cause="Authorization decorator missing on /api/admin/users route in admin.py",
        status="OPEN",
        release_id=r_v24.id
    )
    d2 = Defect(
        bug_id="BUG-102",
        title="E-Commerce Cart Total Calculation Arithmetic Mismatch (+₹100 surcharge)",
        severity="HIGH",
        priority="HIGH",
        module="CART",
        environment="STAGING",
        steps_to_reproduce="1. Add Product A (₹100), B (₹200), C (₹300) to cart\n2. Call POST /api/payments/calculate-cart",
        expected_result="Total calculated as ₹600.00",
        actual_result="Total calculated as ₹700.00 due to hidden legacy surcharge accumulator",
        evidence_json=json.dumps({"items": ["Product A", "Product B", "Product C"], "expected": 600, "actual": 700}),
        root_cause="Legacy surcharge parameter not cleared in payment calculation service",
        status="OPEN",
        release_id=r_v24.id
    )
    d3 = Defect(
        bug_id="BUG-103",
        title="Search API Response Latency SLA Violation (5020ms vs 500ms SLA)",
        severity="HIGH",
        priority="HIGH",
        module="SEARCH",
        environment="STAGING",
        steps_to_reproduce="1. Submit search query 'deployment' on /api/search\n2. Measure latency",
        expected_result="Response time < 500ms",
        actual_result="Response time 5020ms (+1566% regression)",
        evidence_json=json.dumps({"request_id": "REQ-2026-000183", "latency_ms": 5020.0}),
        root_cause="Missing composite index on tasks table causing full table sequential scan",
        status="OPEN",
        release_id=r_v24.id
    )
    d4 = Defect(
        bug_id="BUG-104",
        title="API Contract Schema Regression: Missing 'userId' in Dashboard Summary",
        severity="HIGH",
        priority="HIGH",
        module="CONTRACT",
        environment="STAGING",
        steps_to_reproduce="1. GET /api/dashboard/summary\n2. Inspect response JSON keys",
        expected_result="JSON contains key 'userId'",
        actual_result="Key renamed to 'id' causing breaking contract violation for UI KPI widgets",
        evidence_json=json.dumps({"endpoint": "/api/dashboard/summary", "missing": ["userId"], "unexpected": ["id"]}),
        root_cause="Pydantic model field renamed in commit 3c8e1a without OpenAPI deprecation window",
        status="OPEN",
        release_id=r_v24.id
    )
    db.add_all([d1, d2, d3, d4])
    db.commit()

    # 10. Seed Trace Logs
    trace1 = TraceLog(
        request_id="REQ-2026-000182",
        timestamp=datetime.now(timezone.utc) - timedelta(minutes=15),
        service="WorkHub-Auth",
        endpoint="/api/admin/users",
        method="GET",
        status_code=200,
        duration_ms=35.2,
        client_ip="127.0.0.1",
        request_body=None,
        response_body="[{\"id\":1,\"email\":\"admin@workhub.com\"},{\"id\":2,\"email\":\"manager@workhub.com\"}]",
        logs_json=json.dumps([
            {"time": "10:32:01.104", "message": "Client request received: GET /api/admin/users"},
            {"time": "10:32:01.108", "message": "Correlation ID REQ-2026-000182 assigned"},
            {"time": "10:32:01.112", "message": "RBAC check skipped due to missing role guard decorator"},
            {"time": "10:32:01.120", "message": "Emitted HTTP 200 OK containing restricted user records"}
        ]),
        sql_queries_json=json.dumps(["SELECT id, email, full_name, role FROM users ORDER BY id ASC"]),
        error_message="CRITICAL SECURITY REGRESSION: Employee allowed access to Admin User Directory.",
        release_id=r_v24.id
    )
    trace2 = TraceLog(
        request_id="REQ-2026-000183",
        timestamp=datetime.now(timezone.utc) - timedelta(minutes=10),
        service="WorkHub-Search",
        endpoint="/api/search?q=deployment",
        method="GET",
        status_code=200,
        duration_ms=5020.0,
        client_ip="127.0.0.1",
        request_body=None,
        response_body=None,
        logs_json=json.dumps([
            {"time": "10:33:14.200", "message": "Client query received: 'deployment'"},
            {"time": "10:33:14.210", "message": "Dispatched full-table scan across entity tables"},
            {"time": "10:33:19.180", "message": "Database storage query scan complete in 4960ms"},
            {"time": "10:33:19.220", "message": "Emitted HTTP 200 OK after 5020ms total duration"}
        ]),
        sql_queries_json=json.dumps(["SELECT * FROM tasks WHERE title LIKE '%deployment%' OR description LIKE '%deployment%'"]),
        error_message="PERFORMANCE REGRESSION: Response latency 5020ms exceeds 500ms SLA (+1566%).",
        release_id=r_v24.id
    )
    db.add_all([trace1, trace2])
    db.commit()

    db.close()
    print("[ReleasePilot Seed] Database initialization and seeding completed successfully!")

if __name__ == "__main__":
    init_db_and_seed()
