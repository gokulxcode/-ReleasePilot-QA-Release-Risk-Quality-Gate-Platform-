from typing import Dict, Any, List, Tuple

def calculate_target_scan_risk(
    findings: List[Dict[str, Any]],
    http_result: Dict[str, Any],
    browser_result: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Deterministically calculate multi-factor QA risk score (0-100) and Quality Gate verdict.
    All scores and gate recommendations originate from verified empirical check results.
    """
    critical_findings = [f for f in findings if f.get("severity") == "CRITICAL"]
    high_findings = [f for f in findings if f.get("severity") == "HIGH"]
    warning_findings = [f for f in findings if f.get("severity") == "WARNING"]
    pass_findings = [f for f in findings if f.get("severity") == "PASS"]

    # 1. Availability Factor (Max 25 pts)
    avail_score = 0
    http_status = http_result.get("status_code", 0)
    if not http_result.get("success") or http_status >= 500:
        avail_score = 25
    elif http_status in (404, 403, 401):
        avail_score = 15
    elif 300 <= http_status < 400:
        avail_score = 5
    elif http_status == 200:
        avail_score = 0

    # 2. Performance Factor (Max 15 pts)
    perf_score = 0
    http_duration = http_result.get("duration_ms", 0.0)
    browser_duration = browser_result.get("page_load_duration_ms", 0.0)
    max_duration = max(http_duration, browser_duration)
    if max_duration >= 4000:
        perf_score = 15
    elif max_duration >= 2000:
        perf_score = 8
    else:
        perf_score = 0

    # 3. Browser & Console Errors (Max 20 pts)
    browser_score = 0
    console_errors = browser_result.get("console_errors", [])
    if any("UNCAUGHT" in str(e).upper() for e in console_errors) or len(console_errors) >= 4:
        browser_score = 20
    elif len(console_errors) >= 1:
        browser_score = 10
    else:
        browser_score = 0

    # 4. Network & API Integrity (Max 15 pts)
    network_score = 0
    failed_net = browser_result.get("failed_network_requests", [])
    if len(failed_net) >= 3:
        network_score = 15
    elif len(failed_net) >= 1:
        network_score = 8
    else:
        network_score = 0

    # 5. Broken Resources (Max 10 pts)
    resource_score = 0
    res_findings = [f for f in findings if f.get("category") == "RESOURCES" and f.get("severity") in ("HIGH", "CRITICAL")]
    if res_findings:
        resource_score = 10
    elif any(f.get("category") == "RESOURCES" and f.get("severity") == "WARNING" for f in findings):
        resource_score = 5

    # 6. Security Headers (Max 10 pts)
    security_score = 0
    sec_crit = any(f.get("category") == "SECURITY_HEADERS" and f.get("severity") == "CRITICAL" for f in findings)
    sec_warns = len([f for f in findings if f.get("category") == "SECURITY_HEADERS" and f.get("severity") == "WARNING"])
    if sec_crit:
        security_score = 10
    elif sec_warns >= 2:
        security_score = 7
    elif sec_warns == 1:
        security_score = 4

    # 7. Basic Accessibility Signals (Max 5 pts)
    a11y_score = 0
    a11y_warns = len([f for f in findings if f.get("category") == "ACCESSIBILITY" and f.get("severity") == "WARNING"])
    if a11y_warns >= 3:
        a11y_score = 5
    elif a11y_warns >= 1:
        a11y_score = 3

    # Total Score (0 - 100)
    total_score = min(avail_score + perf_score + browser_score + network_score + resource_score + security_score + a11y_score, 100)

    # Risk Level
    if total_score <= 30:
        risk_level = "LOW"
    elif total_score <= 60:
        risk_level = "MEDIUM"
    elif total_score <= 80:
        risk_level = "HIGH"
    else:
        risk_level = "CRITICAL"

    # Deterministic Quality Gate Decision
    # BLOCK if: HTTP 500/unreachable, or any CRITICAL finding, or total_score >= 81, or > 2 HIGH severity findings
    if len(critical_findings) > 0 or avail_score >= 20 or total_score >= 81 or len(high_findings) >= 3:
        gate_decision = "BLOCK"
    elif total_score > 30 or len(high_findings) > 0 or len(warning_findings) >= 3:
        gate_decision = "CONDITIONAL"
    else:
        gate_decision = "SAFE TO REVIEW"

    factors = [
        {
            "name": "Availability & HTTP Status",
            "weight": 25,
            "score": avail_score,
            "description": f"HTTP {http_status} ({'Online' if http_status == 200 else 'Unhealthy'})",
            "status": "CRITICAL" if avail_score >= 20 else ("WARNING" if avail_score > 0 else "NORMAL")
        },
        {
            "name": "Page Performance & TTFB",
            "weight": 15,
            "score": perf_score,
            "description": f"Peak latency {max_duration:.0f}ms (SLA < 2000ms)",
            "status": "CRITICAL" if perf_score >= 12 else ("WARNING" if perf_score > 0 else "NORMAL")
        },
        {
            "name": "Browser JavaScript Stability",
            "weight": 20,
            "score": browser_score,
            "description": f"{len(console_errors)} runtime console errors detected",
            "status": "CRITICAL" if browser_score >= 18 else ("WARNING" if browser_score > 0 else "NORMAL")
        },
        {
            "name": "Network & API Request Health",
            "weight": 15,
            "score": network_score,
            "description": f"{len(failed_net)} failed client-side network calls",
            "status": "CRITICAL" if network_score >= 12 else ("WARNING" if network_score > 0 else "NORMAL")
        },
        {
            "name": "Static Resource Integrity",
            "weight": 10,
            "score": resource_score,
            "description": "Images, CSS stylesheets, and scripts verification",
            "status": "CRITICAL" if resource_score >= 8 else ("WARNING" if resource_score > 0 else "NORMAL")
        },
        {
            "name": "Security Headers Baseline",
            "weight": 10,
            "score": security_score,
            "description": f"{sec_warns} missing or suboptimal security headers",
            "status": "CRITICAL" if security_score >= 8 else ("WARNING" if security_score > 0 else "NORMAL")
        },
        {
            "name": "Basic Accessibility Signals",
            "weight": 5,
            "score": a11y_score,
            "description": f"{a11y_warns} basic accessibility signals identified",
            "status": "WARNING" if a11y_score > 2 else "NORMAL"
        }
    ]

    recommendations: List[str] = []
    if gate_decision == "BLOCK":
        recommendations.append("DEPLOYMENT BLOCKED: Critical availability, security, or stability findings must be resolved before proceeding.")
        if avail_score >= 20:
            recommendations.append("Resolve HTTP server errors / host unreachable failures on target endpoint.")
        if browser_score >= 15:
            recommendations.append("Fix fatal JavaScript runtime exceptions disrupting client-side application execution.")
        if len(high_findings) > 0:
            recommendations.append(f"Triage and remediate {len(high_findings)} high-severity findings.")
    elif gate_decision == "CONDITIONAL":
        recommendations.append("CONDITIONAL SHIP: Review warning findings with engineering team before approving production rollout.")
        if perf_score > 0:
            recommendations.append("Investigate response latency bottlenecks to meet performance SLA (< 2000ms).")
        if security_score > 0:
            recommendations.append("Configure missing HTTP security headers (HSTS, X-Content-Type-Options, X-Frame-Options).")
        if a11y_score > 0:
            recommendations.append("Address basic accessibility warnings (missing alt attributes, unlabeled inputs).")
    else:
        recommendations.append("SAFE TO REVIEW: All automated black-box QA checks satisfied with low release risk score.")
        recommendations.append("Target application meets standard release readiness criteria.")

    return {
        "risk_score": total_score,
        "risk_level": risk_level,
        "gate_decision": gate_decision,
        "factors": factors,
        "recommendations": recommendations,
        "counts": {
            "total_checks": len(findings),
            "passed": len(pass_findings),
            "warnings": len(warning_findings),
            "failures": len(high_findings),
            "critical": len(critical_findings)
        }
    }
