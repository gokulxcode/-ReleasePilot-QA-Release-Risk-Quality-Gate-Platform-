import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def get_admin_token() -> str:
    res = client.post("/api/auth/login", json={"email": "admin@workhub.com", "password": "admin123"})
    return res.json()["access_token"]

# ----------------------------------------------------
# RELEASEPILOT QA PLATFORM REGRESSION SUITE (20 tests)
# ----------------------------------------------------

def test_regression_list_releases():
    res = client.get("/api/releases")
    assert res.status_code == 200
    releases = res.json()
    assert len(releases) >= 3
    versions = [r["version"] for r in releases]
    assert "v2.3.0" in versions
    assert "v2.4.0" in versions
    assert "v2.5.0" in versions

def test_regression_release_impact_analysis():
    res = client.get("/api/releases/2") # v2.4.0
    assert res.status_code == 200
    data = res.json()
    assert "impact_analysis" in data
    assert len(data["impact_analysis"]) > 0

def test_regression_compare_releases():
    res = client.get("/api/releases/compare/v2.3.0/v2.4.0")
    assert res.status_code == 200
    data = res.json()
    assert data["regression_detected"] is True
    assert data["risk_delta"] > 0

def test_regression_risk_scoring_engine():
    res = client.get("/api/risk/2")
    assert res.status_code == 200
    data = res.json()
    assert data["risk_score"] > 80
    assert data["gate_decision"] == "BLOCK"
    assert len(data["factors"]) == 4

def test_regression_risk_scoring_safe_release():
    res = client.get("/api/risk/1")
    assert res.status_code == 200
    data = res.json()
    assert data["risk_score"] <= 30
    assert data["gate_decision"] == "SHIP"

def test_regression_test_cases_catalog():
    res = client.get("/api/test-cases")
    assert res.status_code == 200
    assert len(res.json()) >= 75

def test_regression_test_cases_filter_module():
    res = client.get("/api/test-cases?module=AUTH")
    assert res.status_code == 200
    assert len(res.json()) >= 5
    for tc in res.json():
        assert tc["module"] == "AUTH"

def test_regression_ai_test_case_generator():
    res = client.post(
        "/api/test-cases/generate",
        json={"requirement_text": "Managers can assign tasks to employees", "module_name": "TASKS"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 10
    assert len(data["test_cases"]) >= 10

def test_regression_failure_lab_status():
    res = client.get("/api/failure/status")
    assert res.status_code == 200
    data = res.json()
    assert data["total_failures_available"] == 8
    assert "failures" in data

def test_regression_failure_lab_toggle_and_reset():
    # Toggle search latency
    toggle_res = client.post("/api/failure/toggle", json={"failure_key": "search_latency", "active": True})
    assert toggle_res.status_code == 200
    assert toggle_res.json()["is_active"] is True

    # Reset
    reset_res = client.post("/api/failure/reset")
    assert reset_res.status_code == 200

    # Verify reset
    status_res = client.get("/api/failure/status")
    assert status_res.json()["active_failures_count"] == 0

def test_regression_api_monitor_endpoints():
    res = client.get("/api/api-monitor/endpoints")
    assert res.status_code == 200
    endpoints = res.json()
    assert len(endpoints) >= 8

def test_regression_api_contract_validation():
    res = client.get("/api/api-monitor/contract-validation")
    assert res.status_code == 200
    data = res.json()
    assert "expected_schema" in data

def test_regression_rbac_matrix_evaluator():
    res = client.get("/api/permissions/matrix")
    assert res.status_code == 200
    data = res.json()
    assert data["total_endpoints_tested"] >= 5
    assert data["total_role_permutations"] >= 15

def test_regression_rca_engine_auth_leak():
    res = client.get("/api/rca/analyze/auth_leak")
    assert res.status_code == 200
    data = res.json()
    assert data["failure_category"] == "AUTHORIZATION_REGRESSION"
    assert data["confidence_score"] >= 90
    assert len(data["timeline_trace"]) >= 4

def test_regression_rca_engine_search_latency():
    res = client.get("/api/rca/analyze/search_latency")
    assert res.status_code == 200
    data = res.json()
    assert data["failure_category"] == "PERFORMANCE_REGRESSION"
    assert data["confidence_score"] >= 90

def test_regression_traces_explorer():
    res = client.get("/api/traces")
    assert res.status_code == 200
    traces = res.json()
    assert len(traces) > 0

def test_regression_defects_list():
    res = client.get("/api/defects")
    assert res.status_code == 200
    defects = res.json()
    assert len(defects) >= 4

def test_regression_defect_creation():
    res = client.post(
        "/api/defects",
        json={
            "title": "Automated Pytest Created Defect",
            "severity": "HIGH",
            "priority": "HIGH",
            "module": "API",
            "steps_to_reproduce": "Step 1\nStep 2",
            "expected_result": "200 OK",
            "actual_result": "500 Error"
        }
    )
    assert res.status_code == 201
    assert res.json()["bug_id"].startswith("BUG-")

def test_regression_release_gate_evaluation_blocked():
    res = client.get("/api/release-gate/evaluate/2")
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "RELEASE BLOCKED"
    assert len(data["blocking_reasons"]) > 0

def test_regression_release_gate_evaluation_safe():
    res = client.get("/api/release-gate/evaluate/3")
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "SAFE TO SHIP"
    assert data["risk_score"] <= 30

def test_regression_observability_pyramid():
    res = client.get("/api/observability/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "pyramid" in data
    assert len(data["pyramid"]) == 3
    assert "trends" in data
