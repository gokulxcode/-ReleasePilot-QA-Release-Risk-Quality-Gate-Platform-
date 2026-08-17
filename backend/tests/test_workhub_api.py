import pytest
import uuid
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

# Helper function to get auth token
def get_auth_token(email: str = "admin@workhub.com", password: str = "admin123") -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

# ----------------------------------------------------
# 1. AUTHENTICATION POSITIVE & NEGATIVE TESTS (8 tests)
# ----------------------------------------------------

def test_auth_valid_admin_login():
    res = client.post("/api/auth/login", json={"email": "admin@workhub.com", "password": "admin123"})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "ADMIN"
    assert data["user"]["email"] == "admin@workhub.com"

def test_auth_valid_manager_login():
    res = client.post("/api/auth/login", json={"email": "manager@workhub.com", "password": "manager123"})
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "MANAGER"

def test_auth_valid_employee_login():
    res = client.post("/api/auth/login", json={"email": "employee@workhub.com", "password": "employee123"})
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "EMPLOYEE"

def test_auth_invalid_password_returns_401():
    res = client.post("/api/auth/login", json={"email": "admin@workhub.com", "password": "wrongpassword99"})
    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "INVALID_CREDENTIALS"

def test_auth_unknown_user_returns_401():
    res = client.post("/api/auth/login", json={"email": "unknown_ghost@workhub.com", "password": "anypassword"})
    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "USER_NOT_FOUND"

def test_auth_empty_email_returns_400():
    res = client.post("/api/auth/login", json={"email": "", "password": "admin123"})
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "EMPTY_EMAIL"

def test_auth_empty_password_returns_400():
    res = client.post("/api/auth/login", json={"email": "admin@workhub.com", "password": ""})
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "EMPTY_PASSWORD"

def test_auth_invalid_email_format_returns_400():
    res = client.post("/api/auth/login", json={"email": "not-an-email-at-all", "password": "admin123"})
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INVALID_EMAIL_FORMAT"

# ----------------------------------------------------
# 2. USER PROFILE & TOKEN HANDLING (4 tests)
# ----------------------------------------------------

def test_users_me_with_valid_token():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "employee@workhub.com"
    assert res.json()["role"] == "EMPLOYEE"

def test_users_me_missing_token_returns_401():
    res = client.get("/api/users/me")
    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "MISSING_TOKEN"

def test_users_me_invalid_token_returns_401():
    res = client.get("/api/users/me", headers={"Authorization": "Bearer invalid_garbage_token"})
    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "INVALID_TOKEN"

def test_auth_logout_returns_200():
    res = client.post("/api/auth/logout")
    assert res.status_code == 200
    assert res.json()["status"] == "SUCCESS"

# ----------------------------------------------------
# 3. PROJECTS CRUD & VALIDATION (6 tests)
# ----------------------------------------------------

def test_get_projects_authenticated():
    token = get_auth_token("admin@workhub.com", "admin123")
    res = client.get("/api/projects", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) > 0

def test_get_project_by_id_exists():
    token = get_auth_token("admin@workhub.com", "admin123")
    res = client.get("/api/projects/1", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["id"] == 1
    assert "name" in res.json()

def test_get_project_not_found_returns_404():
    token = get_auth_token("admin@workhub.com", "admin123")
    res = client.get("/api/projects/99999", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 404
    assert res.json()["detail"]["code"] == "PROJECT_NOT_FOUND"

def test_create_project_manager_role_success():
    token = get_auth_token("manager@workhub.com", "manager123")
    res = client.post(
        "/api/projects",
        json={"name": "Automated Staging Verification Project", "description": "Created via pytest", "status": "ACTIVE"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 201
    assert res.json()["name"] == "Automated Staging Verification Project"

def test_create_project_empty_name_returns_400():
    token = get_auth_token("manager@workhub.com", "manager123")
    res = client.post(
        "/api/projects",
        json={"name": "", "description": "Invalid empty name"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INVALID_NAME"

def test_update_project_success():
    token = get_auth_token("admin@workhub.com", "admin123")
    res = client.put(
        "/api/projects/1",
        json={"description": "Updated project description via test suite"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 200
    assert res.json()["description"] == "Updated project description via test suite"

# ----------------------------------------------------
# 4. TASKS CRUD & FOREIGN KEY VALIDATION (6 tests)
# ----------------------------------------------------

def test_list_tasks_authenticated():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/tasks", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_create_task_success():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks",
        json={
            "title": "Validate Regression Suite Execution",
            "description": "Ensure zero flakiness",
            "project_id": 1,
            "priority": "HIGH",
            "status": "TODO"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 201
    assert res.json()["title"] == "Validate Regression Suite Execution"
    assert res.json()["priority"] == "HIGH"

def test_create_task_empty_title_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks",
        json={"title": "", "project_id": 1},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INVALID_TITLE"

def test_create_task_invalid_project_id_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks",
        json={"title": "Orphaned Task", "project_id": 99999},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INVALID_PROJECT"

def test_update_task_status_to_done():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.put(
        "/api/tasks/1",
        json={"status": "DONE"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 200
    assert res.json()["status"] == "DONE"

def test_get_task_not_found_returns_404():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/tasks/99999", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 404

# ----------------------------------------------------
# 5. COMMENTS & DUPLICATE VALIDATION (4 tests)
# ----------------------------------------------------

def test_add_comment_success():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks/1/comments",
        json={"content": "Unit testing automated comment submission"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 201
    assert res.json()["content"] == "Unit testing automated comment submission"

def test_add_comment_empty_content_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks/1/comments",
        json={"content": ""},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "EMPTY_COMMENT"

def test_add_comment_too_long_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/tasks/1/comments",
        json={"content": "A" * 2500},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "COMMENT_TOO_LONG"

def test_get_task_comments_list():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/tasks/1/comments", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

# ----------------------------------------------------
# 6. SEARCH API & SLA VALIDATION (4 tests)
# ----------------------------------------------------

def test_search_valid_query():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/search?q=Apollo", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["query"] == "Apollo"
    assert data["total_results"] > 0
    assert "latency_ms" in data

def test_search_case_insensitive():
    token = get_auth_token("employee@workhub.com", "employee123")
    res1 = client.get("/api/search?q=apollo", headers={"Authorization": f"Bearer {token}"})
    res2 = client.get("/api/search?q=APOLLO", headers={"Authorization": f"Bearer {token}"})
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json()["total_results"] == res2.json()["total_results"]

def test_search_empty_query_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/search?q=", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "EMPTY_SEARCH_QUERY"

def test_search_zero_results():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.get("/api/search?q=completely_nonexistent_entity_term_xyz", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["total_results"] == 0
    assert len(res.json()["results"]) == 0

# ----------------------------------------------------
# 7. CART & PAYMENT IDEMPOTENCY (4 tests)
# ----------------------------------------------------

def test_calculate_cart_total_arithmetic():
    items = [
        {"id": "item-1", "name": "Product A", "price": 100.0, "quantity": 1},
        {"id": "item-2", "name": "Product B", "price": 200.0, "quantity": 1},
        {"id": "item-3", "name": "Product C", "price": 300.0, "quantity": 1}
    ]
    res = client.post("/api/payments/calculate-cart", json={"items": items})
    assert res.status_code == 200
    assert res.json()["subtotal"] == 600.0
    assert res.json()["total"] == 600.0

def test_checkout_order_success():
    token = get_auth_token("employee@workhub.com", "employee123")
    items = [{"id": "item-1", "name": "QA Subscription License", "price": 150.0, "quantity": 1}]
    test_key = f"IDEMP-TEST-{uuid.uuid4()}"
    res = client.post(
        "/api/payments/checkout",
        json={"items": items, "idempotency_key": test_key},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "PAID"
    assert data["idempotent_replay"] is False
    assert "transaction_id" in data

def test_checkout_order_idempotency_replay():
    token = get_auth_token("employee@workhub.com", "employee123")
    items = [{"id": "item-1", "name": "QA Subscription License", "price": 150.0, "quantity": 1}]
    key = f"IDEMP-REPLAY-{uuid.uuid4()}"
    # First charge
    res1 = client.post(
        "/api/payments/checkout",
        json={"items": items, "idempotency_key": key},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res1.status_code == 200
    # Replay charge with identical idempotency token
    res2 = client.post(
        "/api/payments/checkout",
        json={"items": items, "idempotency_key": key},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res2.status_code == 200
    assert res2.json()["idempotent_replay"] is True
    assert res2.json()["order_id"] == res1.json()["order_id"]

def test_checkout_empty_cart_returns_400():
    token = get_auth_token("employee@workhub.com", "employee123")
    res = client.post(
        "/api/payments/checkout",
        json={"items": []},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "EMPTY_CART"
