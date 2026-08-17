import asyncio
from urllib.parse import urlparse, urljoin
from typing import Dict, Any, List, Set
import httpx

MAX_LINKS_TO_CHECK = 25
LINK_PROBE_TIMEOUT = 5.0

def filter_same_domain_links(discovered_links: List[str], base_url: str) -> List[str]:
    """Filter discovered URLs to absolute same-domain links only, avoiding external crawling."""
    parsed_base = urlparse(base_url)
    base_domain = parsed_base.netloc.lower()
    
    unique_links: Set[str] = set()
    cleaned_list: List[str] = []

    for raw_link in discovered_links:
        if not raw_link or raw_link.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        
        abs_url = urljoin(base_url, raw_link)
        parsed_target = urlparse(abs_url)

        # Ignore non-http schemes
        if parsed_target.scheme.lower() not in ("http", "https"):
            continue

        # Keep same domain (or www subdomain variation)
        target_domain = parsed_target.netloc.lower()
        if target_domain == base_domain or target_domain.endswith("." + base_domain) or base_domain.endswith("." + target_domain):
            normalized = f"{parsed_target.scheme}://{parsed_target.netloc}{parsed_target.path}"
            if parsed_target.query:
                normalized += f"?{parsed_target.query}"
            if normalized not in unique_links and normalized != base_url:
                unique_links.add(normalized)
                cleaned_list.append(normalized)

    return cleaned_list[:MAX_LINKS_TO_CHECK]

async def check_single_link(client: httpx.AsyncClient, link_url: str) -> Dict[str, Any]:
    """Probe a single link with HEAD first, falling back to GET if 405 Method Not Allowed."""
    try:
        resp = await client.head(link_url, timeout=LINK_PROBE_TIMEOUT)
        if resp.status_code == 405:  # Method Not Allowed for HEAD
            resp = await client.get(link_url, timeout=LINK_PROBE_TIMEOUT)
        return {
            "url": link_url,
            "status_code": resp.status_code,
            "success": resp.status_code < 400,
            "error": None
        }
    except httpx.ConnectTimeout:
        return {"url": link_url, "status_code": 0, "success": False, "error": "Timeout (5s)"}
    except Exception as e:
        return {"url": link_url, "status_code": 0, "success": False, "error": str(e)[:100]}

async def validate_discovered_links(discovered_links: List[str], base_url: str) -> Dict[str, Any]:
    """
    Validate links discovered on the target page up to a safe concurrency cap.
    Identifies broken internal links (404s, 500s, timeouts).
    """
    links_to_test = filter_same_domain_links(discovered_links, base_url)
    findings: List[Dict[str, Any]] = []
    checked_count = len(links_to_test)
    passed_count = 0
    broken_links = []
    warning_links = []

    if checked_count == 0:
        return {
            "total_links_discovered": len(discovered_links),
            "internal_links_checked": 0,
            "broken_links_count": 0,
            "findings": [{
                "category": "BROKEN_LINKS",
                "severity": "INFO",
                "title": "No Internal Links to Validate",
                "description": f"Discovered {len(discovered_links)} link(s), but none qualified as distinct internal routes.",
                "evidence": "0 internal routes queued",
                "expected": "Internal navigation routes present",
                "actual": "Single-page or external links only",
                "recommendation": "Ensure navigation routes are declared with standard anchor href attributes."
            }],
            "checked_links": []
        }

    async with httpx.AsyncClient(
        follow_redirects=True,
        headers={"User-Agent": "ReleasePilot-LinkSentinel/2.4.0"}
    ) as client:
        tasks = [check_single_link(client, link) for link in links_to_test]
        results = await asyncio.gather(*tasks)

    checked_results = []
    for res in results:
        checked_results.append(res)
        code = res["status_code"]
        if res["success"]:
            passed_count += 1
        elif code == 404:
            broken_links.append(f"{res['url']} (404 Not Found)")
        elif code >= 500:
            broken_links.append(f"{res['url']} ({code} Server Error)")
        else:
            warning_links.append(f"{res['url']} ({res['error'] or f'HTTP {code}'})")

    # Generate Findings
    if broken_links:
        findings.append({
            "category": "BROKEN_LINKS",
            "severity": "HIGH",
            "title": f"Broken Internal Links Detected ({len(broken_links)} of {checked_count})",
            "description": f"Encountered {len(broken_links)} dead internal link(s) that returned 404 or 5xx.",
            "evidence": "; ".join(broken_links[:4]),
            "expected": "All internal navigation links return HTTP 2xx/3xx",
            "actual": f"{len(broken_links)} dead link(s)",
            "recommendation": "Fix broken route paths or update outdated navigation href targets."
        })
    
    if warning_links:
        findings.append({
            "category": "BROKEN_LINKS",
            "severity": "WARNING",
            "title": f"Degraded Internal Links / Timeouts ({len(warning_links)})",
            "description": f"{len(warning_links)} link(s) timed out or returned client errors during inspection.",
            "evidence": "; ".join(warning_links[:3]),
            "expected": "Fast response (< 5s)",
            "actual": f"{len(warning_links)} timed out / errored",
            "recommendation": "Verify target endpoint health and eliminate slow unindexed routes."
        })

    if not broken_links and not warning_links and checked_count > 0:
        findings.append({
            "category": "BROKEN_LINKS",
            "severity": "PASS",
            "title": f"All Sampled Internal Links Healthy ({checked_count}/{checked_count})",
            "description": f"Verified {checked_count} internal routes with 0 dead links detected.",
            "evidence": f"{checked_count} links returned 2xx/3xx",
            "expected": "100% link integrity",
            "actual": "100% link integrity",
            "recommendation": "Link routing integrity is solid."
        })

    return {
        "total_links_discovered": len(discovered_links),
        "internal_links_checked": checked_count,
        "broken_links_count": len(broken_links),
        "findings": findings,
        "checked_links": checked_results
    }
