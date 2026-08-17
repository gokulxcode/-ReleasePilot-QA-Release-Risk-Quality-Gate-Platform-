import time
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from backend.app.core.config import settings
from backend.app.services.qa_scanner.url_validator import validate_url_security
from backend.app.services.qa_scanner.http_checker import execute_http_checks
from backend.app.services.qa_scanner.security_checker import check_security_headers
from backend.app.services.qa_scanner.page_analyzer import analyze_page_dom
from backend.app.services.qa_scanner.link_checker import validate_discovered_links
from backend.app.services.qa_scanner.resource_checker import validate_page_resources
from backend.app.services.qa_scanner.browser_checker import execute_browser_checks
from backend.app.services.qa_scanner.test_discovery import discover_suggested_test_cases
from backend.app.services.qa_scanner.risk_engine import calculate_target_scan_risk

def call_gemini_summary(scan_summary: Dict[str, Any], url: str) -> Optional[str]:
    """Optional Gemini AI synthesis of black-box findings with deterministic fallback."""
    if not getattr(settings, "GEMINI_API_KEY", ""):
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-3.7-flash")
        
        prompt = f"""You are ReleasePilot, an autonomous QA release gate platform evaluating an external web application: {url}

Scan Summary:
- Risk Score: {scan_summary.get('risk_score')}/100 ({scan_summary.get('risk_level')} risk)
- Quality Gate Decision: {scan_summary.get('gate_decision')}
- Total Checks: {scan_summary.get('counts', {}).get('total_checks')} ({scan_summary.get('counts', {}).get('passed')} Passed, {scan_summary.get('counts', {}).get('warnings')} Warnings, {scan_summary.get('counts', {}).get('failures')} Failures, {scan_summary.get('counts', {}).get('critical')} Critical)
- Discovered Elements: {scan_summary.get('dom_analysis', {}).get('element_counts', {})}

Write a concise 2-3 sentence executive release readiness synthesis for the engineering lead:
1. Summarize primary stability & security findings.
2. State the release verdict and immediate recommended QA focus area.
Output only the synthesis text without bullet points or headers."""

        res = model.generate_content(prompt)
        return res.text.strip()
    except Exception:
        return None

async def execute_full_target_qa_scan(target_url: str, environment: str = "STAGING") -> Dict[str, Any]:
    """
    Execute end-to-end black-box QA scan pipeline across 10 deterministic check categories.
    Collects findings, discovers automated test cases, and calculates release risk.
    """
    start_time = time.time()
    all_findings: List[Dict[str, Any]] = []

    # --- Stage 1: URL & SSRF Validation ---
    url_val = validate_url_security(target_url)
    if not url_val["is_valid"]:
        all_findings.append({
            "category": "AVAILABILITY",
            "severity": "CRITICAL",
            "title": "URL Validation / Security Policy Violation",
            "description": url_val.get("error", "URL validation failed"),
            "evidence": f"URL: {target_url} (Hostname: {url_val.get('hostname', 'N/A')})",
            "expected": "Publicly accessible HTTP/HTTPS target adhering to SSRF security policy",
            "actual": url_val.get("error", "Validation failed"),
            "recommendation": "Provide a valid public HTTP or HTTPS web application URL."
        })
        
        duration_ms = int((time.time() - start_time) * 1000)
        risk_calc = calculate_target_scan_risk(all_findings, {"status_code": 0, "success": False}, {})
        
        return {
            "success": False,
            "url": target_url,
            "environment": environment,
            "duration_ms": duration_ms,
            "findings": all_findings,
            "risk_assessment": risk_calc,
            "dom_analysis": {"element_counts": {}},
            "discovered_test_cases": [],
            "checked_links": [],
            "checked_resources": [],
            "ai_summary": None,
            "error": url_val.get("error")
        }

    normalized_url = url_val["normalized_url"]

    # --- Stage 2: HTTP & SSL Verification ---
    http_res = await execute_http_checks(normalized_url)
    all_findings.extend(http_res.get("findings", []))

    # --- Stage 3: Security Headers Inspection ---
    is_https = normalized_url.startswith("https://")
    sec_findings = check_security_headers(http_res.get("headers", {}), is_https=is_https)
    all_findings.extend(sec_findings)

    # --- Stage 4: DOM & Basic Accessibility Signals ---
    dom_res = analyze_page_dom(http_res.get("html", ""), normalized_url)
    all_findings.extend(dom_res.get("findings", []))

    # --- Stage 5: Internal Link Integrity ---
    link_res = await validate_discovered_links(dom_res.get("discovered_links", []), normalized_url)
    all_findings.extend(link_res.get("findings", []))

    # --- Stage 6: Static Resource Integrity ---
    res_res = await validate_page_resources(dom_res.get("discovered_resources", []), normalized_url)
    all_findings.extend(res_res.get("findings", []))

    # --- Stage 7: Browser Dynamic Automation ---
    browser_res = await execute_browser_checks(normalized_url)
    all_findings.extend(browser_res.get("findings", []))

    # --- Stage 8: Automated Test Case Discovery ---
    discovered_tests = discover_suggested_test_cases(dom_res, normalized_url)

    # --- Stage 9: Deterministic Risk & Quality Gate Evaluation ---
    risk_assessment = calculate_target_scan_risk(all_findings, http_res, browser_res)

    duration_ms = int((time.time() - start_time) * 1000)

    # --- Stage 10: Optional Gemini AI Summary ---
    scan_meta = {
        "risk_score": risk_assessment["risk_score"],
        "risk_level": risk_assessment["risk_level"],
        "gate_decision": risk_assessment["gate_decision"],
        "counts": risk_assessment["counts"],
        "dom_analysis": dom_res
    }
    ai_summary = call_gemini_summary(scan_meta, normalized_url)

    return {
        "success": True,
        "url": normalized_url,
        "environment": environment,
        "duration_ms": duration_ms,
        "status_code": http_res.get("status_code", 0),
        "findings": all_findings,
        "risk_assessment": risk_assessment,
        "dom_analysis": {
            "page_title": dom_res.get("page_title", ""),
            "element_counts": dom_res.get("element_counts", {}),
            "forms_count": len(dom_res.get("forms_metadata", []))
        },
        "discovered_test_cases": discovered_tests,
        "checked_links": link_res.get("checked_links", []),
        "checked_resources": res_res.get("checked_resources", []),
        "browser_executed": browser_res.get("browser_executed", False),
        "ai_summary": f"🤖 AI Release Executive Summary: {ai_summary}" if ai_summary else None
    }
