import pytest
import asyncio
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.qa_scanner.url_validator import validate_url_security
from backend.app.services.qa_scanner.security_checker import check_security_headers
from backend.app.services.qa_scanner.page_analyzer import analyze_page_dom
from backend.app.services.qa_scanner.test_discovery import discover_suggested_test_cases
from backend.app.services.qa_scanner.risk_engine import calculate_target_scan_risk

client = TestClient(app)

# ----------------------------------------------------
# 1. URL VALIDATION & SSRF PROTECTION TESTS
# ----------------------------------------------------

def test_url_validator_valid_public_https():
    res = validate_url_security("https://example.com")
    assert res["is_valid"] is True
    assert res["security_blocked"] is False
    assert res["hostname"] == "example.com"
    assert res["scheme"] == "https"

def test_url_validator_reject_localhost():
    res = validate_url_security("http://localhost:8000/admin")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True
    assert "restricted" in res["error"] or "security policy" in res["error"]

def test_url_validator_reject_loopback_ip():
    res = validate_url_security("http://127.0.0.1:8000")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True

def test_url_validator_reject_private_10_network():
    res = validate_url_security("http://10.0.0.1/internal-dashboard")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True

def test_url_validator_reject_private_192_network():
    res = validate_url_security("http://192.168.1.1/router-admin")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True

def test_url_validator_reject_cloud_metadata_ip():
    res = validate_url_security("http://169.254.169.254/latest/meta-data")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True

def test_url_validator_reject_file_protocol():
    res = validate_url_security("file:///etc/passwd")
    assert res["is_valid"] is False
    assert res["security_blocked"] is True
    assert "Unsupported protocol" in res["error"]

def test_url_validator_reject_empty():
    res = validate_url_security("")
    assert res["is_valid"] is False


# ----------------------------------------------------
# 2. SECURITY HEADERS CHECKER TESTS
# ----------------------------------------------------

def test_security_headers_all_present():
    headers = {
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'self'",
        "Referrer-Policy": "strict-origin-when-cross-origin"
    }
    findings = check_security_headers(headers, is_https=True)
    pass_count = len([f for f in findings if f["severity"] == "PASS"])
    assert pass_count >= 4

def test_security_headers_missing_hsts_and_nosniff():
    headers = {}
    findings = check_security_headers(headers, is_https=True)
    warn_titles = [f["title"] for f in findings if f["severity"] == "WARNING"]
    assert any("HSTS" in t for t in warn_titles)
    assert any("X-Content-Type-Options" in t for t in warn_titles)


# ----------------------------------------------------
# 3. DOM ANALYZER & BASIC ACCESSIBILITY TESTS
# ----------------------------------------------------

def test_page_analyzer_detects_elements_and_a11y_signals():
    sample_html = """
    <html lang="en">
    <head><title>Product Catalog - QA Store</title></head>
    <body>
        <h1>Welcome to QA Store</h1>
        <h2>Featured Items</h2>
        <form action="/login" method="POST">
            <input type="text" name="email" id="email_input" required />
            <input type="password" name="password" id="pass_input" required />
            <button type="submit">Log In</button>
        </form>
        <img src="/logo.png" /> <!-- missing alt -->
        <a href="/products">Products</a>
        <a href="/about">About</a>
    </body>
    </html>
    """
    res = analyze_page_dom(sample_html, "https://store.example.com")
    counts = res["element_counts"]
    assert counts["h1_headings"] == 1
    assert counts["forms"] == 1
    assert counts["links"] == 2
    assert counts["images"] == 1
    assert res["page_title"] == "Product Catalog - QA Store"
    
    # Verify missing alt was captured in accessibility findings
    missing_alt = [f for f in res["findings"] if "Missing alt Attribute" in f["title"]]
    assert len(missing_alt) == 1


# ----------------------------------------------------
# 4. TEST CASE DISCOVERY TESTS
# ----------------------------------------------------

def test_test_discovery_creates_suggested_scenarios():
    dom_data = {
        "page_title": "Enterprise Portal",
        "element_counts": {"links": 5, "buttons": 2, "forms": 1, "inputs": 2},
        "forms_metadata": [{
            "form_index": 1,
            "inputs": [{"type": "text", "name": "email"}, {"type": "password", "name": "pwd"}],
            "method": "POST"
        }]
    }
    tests = discover_suggested_test_cases(dom_data, "https://portal.example.com")
    assert len(tests) >= 4
    test_ids = [t["test_id"] for t in tests]
    assert "TC-AUTO-001" in test_ids
    modules = [t["module"] for t in tests]
    assert "AUTH" in modules


# ----------------------------------------------------
# 5. DETERMINISTIC RISK & QUALITY GATE TESTS
# ----------------------------------------------------

def test_risk_engine_healthy_ship():
    findings = [
        {"category": "AVAILABILITY", "severity": "PASS", "title": "200 OK"},
        {"category": "PERFORMANCE", "severity": "PASS", "title": "Fast TTFB"},
        {"category": "BROWSER_ERRORS", "severity": "PASS", "title": "0 JS errors"}
    ]
    res = calculate_target_scan_risk(findings, {"status_code": 200, "duration_ms": 300.0, "success": True}, {"page_load_duration_ms": 400.0, "console_errors": []})
    assert res["risk_score"] <= 30
    assert res["risk_level"] == "LOW"
    assert res["gate_decision"] in ("SAFE TO REVIEW", "SHIP")

def test_risk_engine_blocks_on_http_500():
    findings = [
        {"category": "AVAILABILITY", "severity": "CRITICAL", "title": "HTTP 500 Server Error"}
    ]
    res = calculate_target_scan_risk(findings, {"status_code": 500, "duration_ms": 500.0, "success": False}, {})
    assert res["gate_decision"] == "BLOCK"
    assert any("DEPLOYMENT BLOCKED" in r for r in res["recommendations"])


# ----------------------------------------------------
# 6. REST API ENDPOINT INTEGRATION TESTS
# ----------------------------------------------------

def test_api_validate_endpoint():
    resp = client.post("/api/releasepilot/targets/validate", json={"url": "https://example.com"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_valid"] is True
    assert data["security_blocked"] is False

def test_api_validate_endpoint_blocks_ssrf():
    resp = client.post("/api/releasepilot/targets/validate", json={"url": "http://127.0.0.1:8000"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_valid"] is False
    assert data["security_blocked"] is True

def test_api_list_and_get_targets():
    resp = client.get("/api/releasepilot/targets")
    assert resp.status_code == 200
    targets = resp.json()
    assert len(targets) >= 1
    t_id = targets[0]["id"]

    detail = client.get(f"/api/releasepilot/targets/{t_id}")
    assert detail.status_code == 200
    assert "recent_scans" in detail.json()

def test_api_get_scan_results_and_report():
    targets = client.get("/api/releasepilot/targets").json()
    t_id = targets[0]["id"]
    detail = client.get(f"/api/releasepilot/targets/{t_id}").json()
    if detail.get("recent_scans"):
        scan_id = detail["recent_scans"][0]["id"]
        res = client.get(f"/api/releasepilot/scans/{scan_id}/results")
        assert res.status_code == 200
        data = res.json()
        assert "findings" in data
        assert "suggested_tests" in data
        assert "risk_score" in data

        rep = client.get(f"/api/releasepilot/scans/{scan_id}/report")
        assert rep.status_code == 200
        assert rep.json()["report_type"] == "RELEASEPILOT_BLACKBOX_QA_AUDIT"

def test_api_create_defect_from_finding():
    targets = client.get("/api/releasepilot/targets").json()
    t_id = targets[0]["id"]
    detail = client.get(f"/api/releasepilot/targets/{t_id}").json()
    if detail.get("recent_scans"):
        scan_id = detail["recent_scans"][0]["id"]
        res = client.get(f"/api/releasepilot/scans/{scan_id}/results").json()
        findings = res.get("findings", [])
        if findings:
            f_id = findings[0]["id"]
            defect_resp = client.post(f"/api/releasepilot/scans/{scan_id}/create-defect", json={
                "finding_id": f_id,
                "severity": "HIGH",
                "priority": "HIGH"
            })
            assert defect_resp.status_code == 200
            data = defect_resp.json()
            assert data["success"] is True
            assert data["bug_id"].startswith("BUG-")
