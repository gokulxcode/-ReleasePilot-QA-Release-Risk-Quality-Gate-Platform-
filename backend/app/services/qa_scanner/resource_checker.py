import asyncio
from urllib.parse import urljoin, urlparse
from typing import Dict, Any, List
import httpx

MAX_RESOURCES_TO_CHECK = 25
RESOURCE_PROBE_TIMEOUT = 5.0

async def check_single_resource(client: httpx.AsyncClient, res_url: str) -> Dict[str, Any]:
    """Probe resource availability with lightweight HEAD / GET."""
    try:
        resp = await client.head(res_url, timeout=RESOURCE_PROBE_TIMEOUT)
        if resp.status_code == 405:
            resp = await client.get(res_url, timeout=RESOURCE_PROBE_TIMEOUT)
        return {
            "url": res_url,
            "status_code": resp.status_code,
            "success": resp.status_code < 400,
            "content_type": resp.headers.get("content-type", ""),
            "error": None
        }
    except httpx.ConnectTimeout:
        return {"url": res_url, "status_code": 0, "success": False, "content_type": "", "error": "Timeout (5s)"}
    except Exception as e:
        return {"url": res_url, "status_code": 0, "success": False, "content_type": "", "error": str(e)[:80]}

async def validate_page_resources(discovered_resources: List[str], base_url: str) -> Dict[str, Any]:
    """
    Validate images, scripts, and stylesheets referenced by the target page.
    Identifies broken images, 404 static assets, and failed CDN links.
    """
    cleaned_urls = []
    for raw in discovered_resources:
        if not raw or raw.startswith("data:"):
            continue
        abs_url = urljoin(base_url, raw)
        parsed = urlparse(abs_url)
        if parsed.scheme.lower() in ("http", "https") and abs_url not in cleaned_urls:
            cleaned_urls.append(abs_url)

    resources_to_test = cleaned_urls[:MAX_RESOURCES_TO_CHECK]
    total_to_check = len(resources_to_test)
    findings: List[Dict[str, Any]] = []

    if total_to_check == 0:
        return {
            "total_resources_discovered": len(discovered_resources),
            "resources_checked": 0,
            "broken_resources_count": 0,
            "findings": [{
                "category": "RESOURCES",
                "severity": "INFO",
                "title": "No External Resources Referenced",
                "description": "Page did not reference external static stylesheets, scripts, or images.",
                "evidence": "0 static assets found in DOM",
                "expected": "Static assets declared via standard HTML tags",
                "actual": "Inline-only or no assets",
                "recommendation": "Maintain asset bundling best practices."
            }],
            "checked_resources": []
        }

    async with httpx.AsyncClient(
        follow_redirects=True,
        headers={"User-Agent": "ReleasePilot-ResourceAuditor/2.4.0"}
    ) as client:
        tasks = [check_single_resource(client, url) for url in resources_to_test]
        results = await asyncio.gather(*tasks)

    broken_resources = []
    warning_resources = []
    passed_count = 0

    for res in results:
        code = res["status_code"]
        if res["success"]:
            passed_count += 1
        elif code in (404, 410):
            broken_resources.append(f"{res['url']} (404 Not Found)")
        elif code >= 500:
            broken_resources.append(f"{res['url']} ({code} Server Error)")
        else:
            warning_resources.append(f"{res['url']} ({res['error'] or f'HTTP {code}'})")

    if broken_resources:
        findings.append({
            "category": "RESOURCES",
            "severity": "HIGH",
            "title": f"Broken Static Resources Detected ({len(broken_resources)} of {total_to_check})",
            "description": f"Encountered {len(broken_resources)} failed image/script/CSS asset(s) returning 404 or 5xx.",
            "evidence": "; ".join(broken_resources[:3]),
            "expected": "All referenced static resources return HTTP 200 OK",
            "actual": f"{len(broken_resources)} broken asset(s)",
            "recommendation": "Fix missing asset filepaths, update CDN references, or remove orphaned script/CSS tags."
        })

    if warning_resources:
        findings.append({
            "category": "RESOURCES",
            "severity": "WARNING",
            "title": f"Resource Load Anomalies ({len(warning_resources)})",
            "description": f"{len(warning_resources)} asset(s) timed out or encountered network issues.",
            "evidence": "; ".join(warning_resources[:3]),
            "expected": "Fast asset delivery from CDN / static server",
            "actual": f"{len(warning_resources)} asset anomalies",
            "recommendation": "Verify CDN cache rules and static asset server configuration."
        })

    if not broken_resources and not warning_resources and total_to_check > 0:
        findings.append({
            "category": "RESOURCES",
            "severity": "PASS",
            "title": f"All Sampled Static Resources Loaded ({total_to_check}/{total_to_check})",
            "description": f"Verified {total_to_check} images, CSS stylesheets, and JavaScript assets without error.",
            "evidence": f"{total_to_check} static assets returned HTTP 2xx/3xx",
            "expected": "100% asset availability",
            "actual": "100% asset availability",
            "recommendation": "Static asset pipeline is operational."
        })

    return {
        "total_resources_discovered": len(discovered_resources),
        "resources_checked": total_to_check,
        "broken_resources_count": len(broken_resources),
        "findings": findings,
        "checked_resources": results
    }
