import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def admin_token():
    return get_token("admin@workhub.com", "admin123")

@pytest.fixture(scope="module")
def manager_token():
    return get_token("manager@workhub.com", "manager123")

@pytest.fixture(scope="module")
def employee_token():
    return get_token("employee@workhub.com", "employee123")

# ----------------------------------------------------
# RBAC BOUNDARY VERIFICATION SUITE
# ----------------------------------------------------

def test_admin_can_access_admin_users(admin_token):
    res = client.get("/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_manager_blocked_from_admin_users(manager_token):
    res = client.get("/api/admin/users", headers={"Authorization": f"Bearer {manager_token}"})
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "AUTHORIZATION_FAILED"

def test_employee_blocked_from_admin_users(employee_token):
    res = client.get("/api/admin/users", headers={"Authorization": f"Bearer {employee_token}"})
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "AUTHORIZATION_FAILED"

def test_admin_can_view_system_stats(admin_token):
    res = client.get("/api/admin/system-stats", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert "total_users" in res.json()

def test_employee_blocked_from_system_stats(employee_token):
    res = client.get("/api/admin/system-stats", headers={"Authorization": f"Bearer {employee_token}"})
    assert res.status_code == 403

def test_admin_can_create_project(admin_token):
    res = client.post(
        "/api/projects",
        json={"name": "Admin Level Project Initiative", "description": "RBAC verification"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 201

def test_manager_can_create_project(manager_token):
    res = client.post(
        "/api/projects",
        json={"name": "Manager Project Initiative", "description": "RBAC verification"},
        headers={"Authorization": f"Bearer {manager_token}"}
    )
    assert res.status_code == 201

def test_employee_blocked_from_creating_project(employee_token):
    res = client.post(
        "/api/projects",
        json={"name": "Employee Unauthorized Project", "description": "Should fail with 403"},
        headers={"Authorization": f"Bearer {employee_token}"}
    )
    assert res.status_code == 403

def test_manager_blocked_from_deleting_project(manager_token):
    res = client.delete("/api/projects/1", headers={"Authorization": f"Bearer {manager_token}"})
    assert res.status_code == 403

def test_employee_blocked_from_deleting_project(employee_token):
    res = client.delete("/api/projects/1", headers={"Authorization": f"Bearer {employee_token}"})
    assert res.status_code == 403

def test_employee_allowed_to_create_task(employee_token):
    res = client.post(
        "/api/tasks",
        json={"title": "Employee Task Creation", "project_id": 1, "priority": "LOW"},
        headers={"Authorization": f"Bearer {employee_token}"}
    )
    assert res.status_code == 201
