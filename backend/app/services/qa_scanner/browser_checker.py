import time
import asyncio
from typing import Dict, Any, List

async def execute_browser_checks(url: str, timeout_ms: int = 15000) -> Dict[str, Any]:
    """
    Execute headless browser automation via Playwright to capture dynamic runtime behaviors:
    - Real page load duration
    - JavaScript console errors & uncaught runtime exceptions
    - Failed client-side network requests & API calls
    - DOM interactive readiness
    """
    console_errors: List[str] = []
    failed_network_requests: List[Dict[str, Any]] = []
    page_load_duration_ms: float = 0.0
    page_title: str = ""
    browser_executed = False
    execution_note = ""

    try:
        from playwright.async_api import async_playwright
        start_time = time.time()
        async with async_playwright() as p:
            # Launch chromium in headless mode
            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]
            )
            context = await browser.new_context(
                user_agent="ReleasePilot-HeadlessBrowser/2.4.0 (Playwright QA Engine)",
                viewport={"width": 1280, "height": 800},
                ignore_https_errors=False
            )
            page = await context.new_page()

            # Listener 1: Capture console errors
            page.on("console", lambda msg: console_errors.append(f"[{msg.type.upper()}] {msg.text}") if msg.type in ["error", "warning"] else None)
            page.on("pageerror", lambda exc: console_errors.append(f"[UNCAUGHT_EXCEPTION] {str(exc)}"))

            # Listener 2: Capture failed network requests
            def handle_response(response):
                if response.status >= 400:
                    failed_network_requests.append({
                        "url": response.url,
                        "status": response.status,
                        "status_text": response.status_text,
                        "resource_type": response.request.resource_type
                    })
            page.on("response", handle_response)

            def handle_request_failed(request):
                failed_network_requests.append({
                    "url": request.url,
                    "status": 0,
                    "status_text": request.failure or "Failed",
                    "resource_type": request.resource_type
                })
            page.on("requestfailed", handle_request_failed)

            # Navigate and wait for DOM load
            load_start = time.time()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                page_load_duration_ms = round((time.time() - load_start) * 1000, 2)
                page_title = await page.title()
                browser_executed = True
                execution_note = "Playwright Chromium headless browser executed successfully."
            except Exception as nav_err:
                page_load_duration_ms = round((time.time() - load_start) * 1000, 2)
                console_errors.append(f"[NAVIGATION_TIMEOUT] {str(nav_err)[:150]}")
                browser_executed = True
                execution_note = f"Navigation encountered timeout: {str(nav_err)[:100]}"

            await context.close()
            await browser.close()

    except ImportError:
        browser_executed = False
        execution_note = "Playwright Python library not imported — dynamic browser analysis skipped."
    except Exception as e:
        browser_executed = False
        execution_note = f"Playwright browser engine could not be spawned: {str(e)[:120]}. (DOM and HTTP static analysis applied)."

    findings: List[Dict[str, Any]] = []

    if not browser_executed:
        findings.append({
            "category": "BROWSER_ERRORS",
            "severity": "INFO",
            "title": "Headless Browser Automation Status",
            "description": execution_note,
            "evidence": "Browser check status: Non-browser fallback mode",
            "expected": "Headless Chromium execution",
            "actual": execution_note,
            "recommendation": "Install playwright browser binaries (`playwright install chromium`) to enable dynamic DOM interaction tests."
        })
        return {
            "browser_executed": False,
            "page_load_duration_ms": 0.0,
            "console_errors": [],
            "failed_network_requests": [],
            "findings": findings,
            "execution_note": execution_note
        }

    # 1. Page Load Performance Finding
    if page_load_duration_ms < 2000:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "PASS",
            "title": f"Dynamic Page Load Fast ({page_load_duration_ms}ms)",
            "description": f"Browser DOM Content Loaded event fired in {page_load_duration_ms}ms.",
            "evidence": f"DOM ready in {page_load_duration_ms}ms",
            "expected": "< 2000ms DOM readiness",
            "actual": f"{page_load_duration_ms}ms",
            "recommendation": "Client-side page load speed is optimal."
        })
    elif 2000 <= page_load_duration_ms < 4000:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "WARNING",
            "title": f"Moderate Page Load Latency ({page_load_duration_ms}ms)",
            "description": f"Page load duration was {page_load_duration_ms}ms, approaching threshold.",
            "evidence": f"DOM ready in {page_load_duration_ms}ms",
            "expected": "< 2000ms",
            "actual": f"{page_load_duration_ms}ms",
            "recommendation": "Analyze JavaScript bundle sizes, reduce render-blocking resources, and defer non-critical scripts."
        })
    else:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "HIGH",
            "title": f"Slow Page Load Duration ({page_load_duration_ms}ms)",
            "description": f"Browser page load took {page_load_duration_ms}ms which exceeds acceptable QA threshold (> 4000ms).",
            "evidence": f"{page_load_duration_ms}ms total render time",
            "expected": "< 2000ms",
            "actual": f"{page_load_duration_ms}ms",
            "recommendation": "Audit client-side hydration, compress heavy assets, and optimize main-thread execution time."
        })

    # 2. JavaScript Console Error Findings
    err_count = len(console_errors)
    if err_count == 0:
        findings.append({
            "category": "BROWSER_ERRORS",
            "severity": "PASS",
            "title": "Clean Browser Console (0 JavaScript Errors)",
            "description": "Zero JavaScript console errors or uncaught runtime exceptions observed during page rendering.",
            "evidence": "0 console.error logs recorded",
            "expected": "0 runtime console errors",
            "actual": "0 runtime console errors",
            "recommendation": "Client-side script stability is confirmed."
        })
    elif err_count <= 3:
        findings.append({
            "category": "BROWSER_ERRORS",
            "severity": "WARNING",
            "title": f"JavaScript Console Warnings / Errors ({err_count})",
            "description": f"Encountered {err_count} console warning(s) or minor error(s) during execution.",
            "evidence": "; ".join(console_errors[:2]),
            "expected": "0 console error logs",
            "actual": f"{err_count} console issues",
            "recommendation": "Inspect browser console logs and debug non-critical script anomalies."
        })
    else:
        findings.append({
            "category": "BROWSER_ERRORS",
            "severity": "HIGH",
            "title": f"Multiple JavaScript Console Errors ({err_count})",
            "description": f"Detected {err_count} JavaScript errors or uncaught exceptions during browser execution.",
            "evidence": "; ".join(console_errors[:3]),
            "expected": "0 runtime errors",
            "actual": f"{err_count} uncaught console errors",
            "recommendation": "Fix client-side JavaScript errors causing UI degradation or broken event listeners."
        })

    # 3. Failed Browser Network Requests
    failed_net_count = len(failed_network_requests)
    if failed_net_count == 0:
        findings.append({
            "category": "NETWORK",
            "severity": "PASS",
            "title": "All Browser Network Requests Succeeded",
            "description": "All asynchronous XHR/fetch and asset network requests resolved with HTTP status < 400.",
            "evidence": "0 failed network calls",
            "expected": "100% network request success rate",
            "actual": "100% network request success rate",
            "recommendation": "Network API communication is healthy."
        })
    else:
        sample_fails = [f"{r['url']} ({r['status']} {r['status_text']})" for r in failed_network_requests[:3]]
        findings.append({
            "category": "NETWORK",
            "severity": "HIGH",
            "title": f"Failed Client-Side Network Requests ({failed_net_count})",
            "description": f"Discovered {failed_net_count} failed background API or resource requests during page load.",
            "evidence": "; ".join(sample_fails),
            "expected": "HTTP 2xx for all client-side API and resource requests",
            "actual": f"{failed_net_count} failed requests",
            "recommendation": "Investigate failing API endpoints, CORS policies, or missing static CDN files."
        })

    return {
        "browser_executed": True,
        "page_load_duration_ms": page_load_duration_ms,
        "page_title": page_title,
        "console_errors": console_errors,
        "failed_network_requests": failed_network_requests,
        "findings": findings,
        "execution_note": execution_note
    }
