import time
import ssl
import socket
from urllib.parse import urlparse
from typing import Dict, Any, List, Optional
import httpx

DEFAULT_TIMEOUT_SECONDS = 10.0
MAX_RESPONSE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

def check_ssl_certificate(hostname: str, port: int = 443) -> Dict[str, Any]:
    """Inspect SSL/TLS certificate validity for HTTPS target."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=5.0) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                cipher = ssock.cipher()
                version = ssock.version()
                return {
                    "ssl_valid": True,
                    "version": version,
                    "cipher": cipher[0] if cipher else "Unknown",
                    "subject": dict(x[0] for x in cert.get("subject", [])),
                    "issuer": dict(x[0] for x in cert.get("issuer", [])),
                    "not_after": cert.get("notAfter"),
                    "error": None
                }
    except ssl.SSLCertVerificationError as e:
        return {
            "ssl_valid": False,
            "error": f"SSL Certificate Verification Failed: {str(e)}",
            "is_critical": True
        }
    except Exception as e:
        return {
            "ssl_valid": False,
            "error": f"SSL Handshake Error: {str(e)}",
            "is_critical": False
        }

async def execute_http_checks(url: str, timeout_sec: float = DEFAULT_TIMEOUT_SECONDS) -> Dict[str, Any]:
    """
    Execute deterministic HTTP availability and performance checks.
    Captures status code, response time, redirects, headers, and SSL signals.
    """
    parsed = urlparse(url)
    is_https = parsed.scheme.lower() == "https"
    ssl_info = None

    if is_https and parsed.hostname:
        port = parsed.port or 443
        ssl_info = check_ssl_certificate(parsed.hostname, port)

    findings: List[Dict[str, Any]] = []
    response_body = ""
    status_code = 0
    duration_ms = 0.0
    headers_dict = {}
    final_url = url
    redirect_chain = []

    start_time = time.time()
    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=timeout_sec,
            headers={
                "User-Agent": "ReleasePilot-QAScanner/2.4.0 (Autonomous Quality Gate; +https://github.com/releasepilot)",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5"
            }
        ) as client:
            resp = await client.get(url)
            duration_ms = round((time.time() - start_time) * 1000, 2)
            status_code = resp.status_code
            final_url = str(resp.url)
            headers_dict = dict(resp.headers)
            
            # Track redirect history if any
            if resp.history:
                redirect_chain = [f"{r.status_code} -> {r.url}" for r in resp.history]

            # Read text safely within size cap
            content = resp.content[:MAX_RESPONSE_SIZE_BYTES]
            try:
                response_body = content.decode(resp.encoding or "utf-8", errors="replace")
            except Exception:
                response_body = str(content)

    except httpx.ConnectTimeout:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        findings.append({
            "category": "AVAILABILITY",
            "severity": "CRITICAL",
            "title": "Connection Timeout",
            "description": f"Target server failed to respond within {timeout_sec}s timeout limit.",
            "evidence": f"Request to {url} timed out after {duration_ms}ms",
            "expected": "HTTP response within SLA threshold (< 5000ms)",
            "actual": f"ConnectTimeout after {duration_ms}ms",
            "recommendation": "Check target infrastructure uptime, firewall rules, and network connectivity."
        })
        return {
            "success": False,
            "status_code": 0,
            "duration_ms": duration_ms,
            "findings": findings,
            "headers": {},
            "html": "",
            "ssl_info": ssl_info,
            "final_url": url,
            "redirect_chain": []
        }
    except httpx.ConnectError as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        findings.append({
            "category": "AVAILABILITY",
            "severity": "CRITICAL",
            "title": "Connection Refused / Network Error",
            "description": f"Could not establish TCP connection with target server.",
            "evidence": str(e),
            "expected": "Active HTTP/HTTPS listening port",
            "actual": "Connection Refused / Host Unreachable",
            "recommendation": "Verify target DNS records and host port status."
        })
        return {
            "success": False,
            "status_code": 0,
            "duration_ms": duration_ms,
            "findings": findings,
            "headers": {},
            "html": "",
            "ssl_info": ssl_info,
            "final_url": url,
            "redirect_chain": []
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        findings.append({
            "category": "AVAILABILITY",
            "severity": "CRITICAL",
            "title": "HTTP Request Exception",
            "description": f"Encountered unexpected network transport error: {str(e)}",
            "evidence": str(e),
            "expected": "Clean HTTP 200/3xx response",
            "actual": f"Exception: {type(e).__name__}",
            "recommendation": "Review network routes and target server configuration."
        })
        return {
            "success": False,
            "status_code": 0,
            "duration_ms": duration_ms,
            "findings": findings,
            "headers": {},
            "html": "",
            "ssl_info": ssl_info,
            "final_url": url,
            "redirect_chain": []
        }

    # 1. Availability Status Code Classification
    if status_code == 200:
        findings.append({
            "category": "AVAILABILITY",
            "severity": "PASS",
            "title": "HTTP Availability Check Passed",
            "description": f"Target application is online and returned HTTP 200 OK.",
            "evidence": f"HTTP {status_code} in {duration_ms}ms",
            "expected": "HTTP 200 OK",
            "actual": f"HTTP {status_code}",
            "recommendation": "Target is operational."
        })
    elif 300 <= status_code < 400:
        findings.append({
            "category": "AVAILABILITY",
            "severity": "INFO",
            "title": f"HTTP Redirect ({status_code})",
            "description": f"Target URL redirects to {final_url}.",
            "evidence": f"Redirect chain: {' -> '.join(redirect_chain) if redirect_chain else final_url}",
            "expected": "HTTP 200 or clean permanent redirect",
            "actual": f"HTTP {status_code}",
            "recommendation": "Ensure redirect target is canonical and maintains HTTPS."
        })
    elif 400 <= status_code < 500:
        findings.append({
            "category": "AVAILABILITY",
            "severity": "WARNING" if status_code == 401 or status_code == 403 else "HIGH",
            "title": f"HTTP Client Error ({status_code})",
            "description": f"Target returned client error status {status_code}.",
            "evidence": f"HTTP Status {status_code} from {final_url}",
            "expected": "HTTP 200 OK",
            "actual": f"HTTP {status_code}",
            "recommendation": "Verify target endpoint path and authentication requirements."
        })
    elif status_code >= 500:
        findings.append({
            "category": "AVAILABILITY",
            "severity": "CRITICAL",
            "title": f"HTTP Server Error ({status_code})",
            "description": f"Target server returned internal server error status {status_code}.",
            "evidence": f"HTTP {status_code} returned by backend",
            "expected": "HTTP 200 OK",
            "actual": f"HTTP {status_code}",
            "recommendation": "Critical backend defect: check server logs, database connections, and unhandled exceptions."
        })

    # 2. Performance SLA Checks
    if duration_ms < 1500:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "PASS",
            "title": "Initial Response Latency Within SLA",
            "description": f"Initial HTML response received in {duration_ms}ms (Target SLA < 2000ms).",
            "evidence": f"{duration_ms}ms TTFB",
            "expected": "< 2000ms",
            "actual": f"{duration_ms}ms",
            "recommendation": "Performance is healthy."
        })
    elif 1500 <= duration_ms < 3500:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "WARNING",
            "title": "Degraded Response Latency",
            "description": f"Response took {duration_ms}ms which approaches maximum allowable threshold.",
            "evidence": f"{duration_ms}ms latency",
            "expected": "< 2000ms",
            "actual": f"{duration_ms}ms",
            "recommendation": "Investigate database queries, TTFB, caching, and CDN acceleration."
        })
    else:
        findings.append({
            "category": "PERFORMANCE",
            "severity": "HIGH",
            "title": "Severe Response Latency Degradation",
            "description": f"Target response time of {duration_ms}ms severely exceeds release performance SLA (> 3500ms).",
            "evidence": f"{duration_ms}ms latency",
            "expected": "< 2000ms",
            "actual": f"{duration_ms}ms",
            "recommendation": "Block deployment until performance regression is triaged and optimized."
        })

    # 3. SSL Certificate Findings
    if ssl_info:
        if ssl_info.get("ssl_valid"):
            findings.append({
                "category": "SECURITY_HEADERS",
                "severity": "PASS",
                "title": f"Valid TLS Certificate ({ssl_info.get('version', 'TLS')})",
                "description": f"Secure TLS handshake established using cipher {ssl_info.get('cipher')}.",
                "evidence": f"Issuer: {ssl_info.get('issuer', {}).get('commonName', 'Verified CA')}, Expires: {ssl_info.get('not_after', 'Valid')}",
                "expected": "Trusted CA signed certificate",
                "actual": "Valid TLS certificate active",
                "recommendation": "Maintain TLS certificate renewal automation."
            })
        elif ssl_info.get("is_critical"):
            findings.append({
                "category": "SECURITY_HEADERS",
                "severity": "CRITICAL",
                "title": "Invalid or Untrusted SSL/TLS Certificate",
                "description": ssl_info.get("error", "SSL verification failed"),
                "evidence": ssl_info.get("error", ""),
                "expected": "Valid certificate from trusted Root CA",
                "actual": "Untrusted / Expired / Invalid SSL",
                "recommendation": "Replace self-signed or expired certificate with a trusted CA certificate before release."
            })

    return {
        "success": True,
        "status_code": status_code,
        "duration_ms": duration_ms,
        "findings": findings,
        "headers": headers_dict,
        "html": response_body,
        "ssl_info": ssl_info,
        "final_url": final_url,
        "redirect_chain": redirect_chain
    }
