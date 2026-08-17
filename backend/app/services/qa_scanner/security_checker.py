from typing import Dict, Any, List

def check_security_headers(headers: Dict[str, str], is_https: bool = True) -> List[Dict[str, Any]]:
    """
    Deterministically analyze HTTP security headers.
    Classifies findings into PASS, WARNING, or RECOMMENDATION with clear evidence and actionable fixes.
    """
    findings: List[Dict[str, Any]] = []
    
    # Normalize headers to lowercase keys for reliable lookup
    norm_headers = {k.lower(): v for k, v in headers.items()}

    # 1. Strict-Transport-Security (HSTS)
    if is_https:
        hsts = norm_headers.get("strict-transport-security")
        if hsts:
            findings.append({
                "category": "SECURITY_HEADERS",
                "severity": "PASS",
                "title": "HSTS Enforced (Strict-Transport-Security)",
                "description": "HTTP Strict Transport Security header is present to prevent SSL stripping attacks.",
                "evidence": f"Strict-Transport-Security: {hsts}",
                "expected": "max-age >= 10886400 (at least 18 weeks)",
                "actual": hsts,
                "recommendation": "Maintain HSTS policy in production."
            })
        else:
            findings.append({
                "category": "SECURITY_HEADERS",
                "severity": "WARNING",
                "title": "Missing Strict-Transport-Security (HSTS)",
                "description": "The target does not declare HSTS on HTTPS. Clients may initially attempt unencrypted HTTP connections.",
                "evidence": "Strict-Transport-Security header not present in response",
                "expected": "Strict-Transport-Security: max-age=31536000; includeSubDomains; preload",
                "actual": "Header missing",
                "recommendation": "Configure Strict-Transport-Security with a minimum max-age of 1 year on your load balancer or reverse proxy."
            })

    # 2. X-Content-Type-Options
    xcto = norm_headers.get("x-content-type-options")
    if xcto and "nosniff" in xcto.lower():
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "PASS",
            "title": "MIME-Type Sniffing Protection Enabled",
            "description": "X-Content-Type-Options header is set to 'nosniff' to prevent browser MIME confusion attacks.",
            "evidence": f"X-Content-Type-Options: {xcto}",
            "expected": "nosniff",
            "actual": xcto,
            "recommendation": "Keep 'nosniff' configured across all static and dynamic responses."
        })
    else:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "WARNING",
            "title": "Missing X-Content-Type-Options: nosniff",
            "description": "Browser may attempt to sniff MIME types from payload content, risking script execution from uploaded media.",
            "evidence": f"Header value: '{xcto or 'Not Present'}'",
            "expected": "X-Content-Type-Options: nosniff",
            "actual": xcto or "Missing",
            "recommendation": "Add 'X-Content-Type-Options: nosniff' header to all server responses."
        })

    # 3. X-Frame-Options / Clickjacking Protection
    xfo = norm_headers.get("x-frame-options")
    csp = norm_headers.get("content-security-policy", "")
    has_frame_ancestors = "frame-ancestors" in csp.lower()

    if (xfo and xfo.upper() in ["DENY", "SAMEORIGIN"]) or has_frame_ancestors:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "PASS",
            "title": "Clickjacking Protection Configured",
            "description": "Page framing is restricted via X-Frame-Options or CSP frame-ancestors.",
            "evidence": f"X-Frame-Options: {xfo or 'None'} | CSP frame-ancestors: {'Yes' if has_frame_ancestors else 'No'}",
            "expected": "DENY, SAMEORIGIN, or CSP frame-ancestors directive",
            "actual": xfo or "CSP frame-ancestors configured",
            "recommendation": "Maintain framing protection to prevent UI redressing / clickjacking."
        })
    else:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "WARNING",
            "title": "Clickjacking Protection Incomplete",
            "description": "Neither X-Frame-Options nor CSP frame-ancestors is configured to prevent iframe embedding.",
            "evidence": "X-Frame-Options missing and no frame-ancestors found in CSP",
            "expected": "X-Frame-Options: DENY or SAMEORIGIN",
            "actual": "No framing restrictions declared",
            "recommendation": "Set 'X-Frame-Options: SAMEORIGIN' or CSP 'frame-ancestors \\'self\\'' to prevent clickjacking attacks."
        })

    # 4. Content-Security-Policy (CSP)
    if csp:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "PASS",
            "title": "Content-Security-Policy (CSP) Active",
            "description": "Content Security Policy is defined to mitigate Cross-Site Scripting (XSS) and data injection.",
            "evidence": f"CSP length: {len(csp)} chars",
            "expected": "Defined CSP directives",
            "actual": f"Active CSP ({csp[:60]}...)",
            "recommendation": "Regularly audit CSP directives to eliminate 'unsafe-inline' where feasible."
        })
    else:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "INFO",
            "title": "Missing Content-Security-Policy (CSP)",
            "description": "No Content-Security-Policy header was detected. CSP provides defense-in-depth against XSS vulnerabilities.",
            "evidence": "Content-Security-Policy header not provided",
            "expected": "Content-Security-Policy: default-src 'self' ...",
            "actual": "Header missing",
            "recommendation": "Implement a restrictive Content-Security-Policy header in staging before production rollout."
        })

    # 5. Referrer-Policy
    ref_pol = norm_headers.get("referrer-policy")
    if ref_pol:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "PASS",
            "title": "Referrer-Policy Defined",
            "description": "Referrer-Policy controls what information is included in Referer headers on navigation.",
            "evidence": f"Referrer-Policy: {ref_pol}",
            "expected": "strict-origin-when-cross-origin, no-referrer, or same-origin",
            "actual": ref_pol,
            "recommendation": "Maintain strict Referrer-Policy."
        })
    else:
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "INFO",
            "title": "Unspecified Referrer-Policy",
            "description": "No explicit Referrer-Policy header set. Modern browsers default to strict-origin-when-cross-origin.",
            "evidence": "Referrer-Policy header missing",
            "expected": "Referrer-Policy: strict-origin-when-cross-origin",
            "actual": "Using browser default",
            "recommendation": "Explicitly define 'Referrer-Policy: strict-origin-when-cross-origin' to protect sensitive URL parameters."
        })

    # 6. Server Banner / Technology Disclosure Check
    server = norm_headers.get("server")
    x_powered_by = norm_headers.get("x-powered-by")
    if x_powered_by or (server and any(char.isdigit() for char in server)):
        findings.append({
            "category": "SECURITY_HEADERS",
            "severity": "INFO",
            "title": "Server Information Disclosure",
            "description": "Target server headers disclose technology stack versions (e.g. detailed server software or X-Powered-By).",
            "evidence": f"Server: '{server or 'N/A'}' | X-Powered-By: '{x_powered_by or 'N/A'}'",
            "expected": "Generic server header with version suppressed",
            "actual": f"{server or ''} {x_powered_by or ''}".strip(),
            "recommendation": "Mask or remove server version tokens and X-Powered-By headers in production."
        })

    return findings
