from typing import Dict, Any, List

def discover_suggested_test_cases(dom_analysis: Dict[str, Any], url: str) -> List[Dict[str, Any]]:
    """
    Generate deterministic suggested QA test scenarios based on discovered page elements.
    Labeled as 'Suggested / Discovered Test' for QA engineers to review and add to their test suite.
    """
    suggested_tests: List[Dict[str, Any]] = []
    element_counts = dom_analysis.get("element_counts", {})
    forms_metadata = dom_analysis.get("forms_metadata", [])
    title = dom_analysis.get("page_title", "Target Web Application")
    test_counter = 1

    # 1. Base URL Availability & Rendering Verification
    suggested_tests.append({
        "test_id": f"TC-AUTO-{test_counter:03d}",
        "title": f"Verify Page Accessibility and Title Rendering ('{title[:30]}')",
        "module": "PAGE_LOAD",
        "test_type": "UI",
        "priority": "CRITICAL",
        "preconditions": f"Target URL '{url}' is reachable on standard port.",
        "steps": f"1. Navigate to '{url}'\n2. Wait for DOM content to finish loading\n3. Verify HTTP status is 200 OK\n4. Verify window.document.title matches '{title}'",
        "expected_result": "Page renders cleanly within 2000ms with expected title and zero fatal JS exceptions.",
        "tags": "smoke,automated,discovery"
    })
    test_counter += 1

    # 2. Form Tests (Login / Authentication / Input Forms)
    for f_idx, form in enumerate(forms_metadata, 1):
        inputs = form.get("inputs", [])
        has_password = any(i.get("type") == "password" for i in inputs)
        has_email = any(i.get("type") == "email" or "email" in i.get("name", "").lower() for i in inputs)
        has_search = any("search" in i.get("name", "").lower() or i.get("type") == "search" for i in inputs)
        
        if has_password:
            # Login / Auth Form Scenarios
            suggested_tests.append({
                "test_id": f"TC-AUTO-{test_counter:03d}",
                "title": f"Authentication Form Positive Login Submission (Form #{f_idx})",
                "module": "AUTH",
                "test_type": "SECURITY",
                "priority": "CRITICAL",
                "preconditions": "Valid test user credentials configured.",
                "steps": f"1. Open '{url}'\n2. Fill username/email field\n3. Fill password field with valid string\n4. Click submit button",
                "expected_result": "User session established, authentication cookie or JWT issued, redirect to dashboard.",
                "tags": "auth,security,smoke"
            })
            test_counter += 1

            suggested_tests.append({
                "test_id": f"TC-AUTO-{test_counter:03d}",
                "title": f"Authentication Negative Validation - Empty Password (Form #{f_idx})",
                "module": "AUTH",
                "test_type": "NEGATIVE",
                "priority": "HIGH",
                "preconditions": "Login page loaded.",
                "steps": f"1. Enter valid email/username\n2. Leave password field blank\n3. Click Submit",
                "expected_result": "Form prevents submission or backend responds HTTP 400 with 'Password required' message.",
                "tags": "auth,validation,negative"
            })
            test_counter += 1

        elif has_search:
            # Search Form Scenarios
            suggested_tests.append({
                "test_id": f"TC-AUTO-{test_counter:03d}",
                "title": f"Search Input Query Execution and SLA Latency (Form #{f_idx})",
                "module": "SEARCH",
                "test_type": "FUNCTIONAL",
                "priority": "HIGH",
                "preconditions": "Target search page active.",
                "steps": f"1. Enter query 'test'\n2. Press Enter or click Search\n3. Measure response duration",
                "expected_result": "Results list returned in < 1000ms with matching highlighted keywords.",
                "tags": "search,performance,functional"
            })
            test_counter += 1

            suggested_tests.append({
                "test_id": f"TC-AUTO-{test_counter:03d}",
                "title": f"Search Boundary & Special Characters Sanitization (Form #{f_idx})",
                "module": "SEARCH",
                "test_type": "SECURITY",
                "priority": "HIGH",
                "preconditions": "Search bar visible.",
                "steps": "1. Inject test payload: \"'><script>alert(1)</script> OR 1=1\"\n2. Execute search\n3. Inspect rendered HTML",
                "expected_result": "Payload safely escaped; zero XSS alert triggers; clean zero-result message returned.",
                "tags": "security,xss,boundary"
            })
            test_counter += 1

        else:
            # Generic Data Form Scenarios
            suggested_tests.append({
                "test_id": f"TC-AUTO-{test_counter:03d}",
                "title": f"Generic Form Field Validation & Submission (Form #{f_idx})",
                "module": "FORMS",
                "test_type": "FUNCTIONAL",
                "priority": "MEDIUM",
                "preconditions": f"Form #{f_idx} with {len(inputs)} input fields present in DOM.",
                "steps": f"1. Fill all required fields ({len(inputs)} discovered)\n2. Submit form via {form.get('method', 'POST')}\n3. Check server response",
                "expected_result": "Form succeeds with success notification or HTTP 200/201 response.",
                "tags": "forms,functional"
            })
            test_counter += 1

    # 3. Navigation & Links Integrity Test
    if element_counts.get("links", 0) > 0:
        suggested_tests.append({
            "test_id": f"TC-AUTO-{test_counter:03d}",
            "title": f"Navigation Links Integrity ({element_counts.get('links')} Discovered Links)",
            "module": "NAVIGATION",
            "test_type": "REGRESSION",
            "priority": "MEDIUM",
            "preconditions": "Application homepage loaded.",
            "steps": f"1. Iterate through discovered anchor links\n2. Click each primary route\n3. Assert no 404 or 500 error pages encountered",
            "expected_result": "All primary navigation links resolve to valid target pages without broken route errors.",
            "tags": "regression,navigation"
        })
        test_counter += 1

    # 4. Mobile Responsiveness and Touch Target Test
    suggested_tests.append({
        "test_id": f"TC-AUTO-{test_counter:03d}",
        "title": "Mobile Viewport Rendering & Touch Target Accessibility",
        "module": "RESPONSIVENESS",
        "test_type": "UI",
        "priority": "MEDIUM",
        "preconditions": "Browser viewport set to 375x667 (Mobile iPhone SE).",
        "steps": "1. Resize viewport to 375x667\n2. Inspect horizontal scrolling\n3. Verify hamburger menu or navigation collapsed\n4. Verify button tap target minimum size (48x48px)",
        "expected_result": "No horizontal scroll overflow occurs; elements wrap fluidly; tap targets are accessible.",
        "tags": "ui,mobile,accessibility"
    })
    test_counter += 1

    # 5. Performance Under Network Throttling
    suggested_tests.append({
        "test_id": f"TC-AUTO-{test_counter:03d}",
        "title": "Page Load Performance Under Slow 3G Emulation",
        "module": "PERFORMANCE",
        "test_type": "PERFORMANCE",
        "priority": "LOW",
        "preconditions": "Network conditions throttled to Fast 3G (1.6 Mbps down, 750 kbps up, 150ms RTT).",
        "steps": f"1. Enable network throttling\n2. Navigate to '{url}'\n3. Measure Time to Interactive (TTI)",
        "expected_result": "Critical above-the-fold content rendered within 4500ms; lazy loaded resources deferred.",
        "tags": "performance,network"
    })

    return suggested_tests
