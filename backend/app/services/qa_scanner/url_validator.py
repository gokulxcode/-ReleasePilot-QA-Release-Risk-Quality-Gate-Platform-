import re
import socket
import ipaddress
from urllib.parse import urlparse
from typing import Dict, Any, Tuple, Optional

# Disallowed hostname suffixes and patterns
BLOCKED_HOSTNAME_PATTERNS = [
    r"^localhost$",
    r".*\.localhost$",
    r".*\.local$",
    r".*\.internal$",
    r".*\.lan$",
    r".*\.corp$",
    r"^127\.",
    r"^0\.",
    r"^169\.254\.",
    r"^10\.",
    r"^192\.168\.",
    r"^172\.(1[6-9]|2[0-9]|3[0-1])\."
]

def is_ip_address_private(ip_str: str) -> Tuple[bool, str]:
    """Check if an IP address string is in a private, loopback, or reserved range."""
    try:
        ip = ipaddress.ip_address(ip_str)
        if ip.is_loopback:
            return True, "Loopback IP address (127.0.0.0/8 or ::1)"
        if ip.is_private:
            return True, "Private RFC 1918 / RFC 4193 network address"
        if ip.is_link_local:
            return True, "Link-local cloud metadata address (169.254.0.0/16 or fe80::/10)"
        if ip.is_multicast:
            return True, "Multicast IP address"
        if ip.is_reserved:
            return True, "Reserved network address range"
        if ip.is_unspecified:
            return True, "Unspecified network address (0.0.0.0)"
        return False, ""
    except ValueError:
        return False, ""

def validate_url_security(raw_url: str) -> Dict[str, Any]:
    """
    Validate target URL format and enforce strict SSRF protection rules.
    Returns structured validation result with security approval status.
    """
    if not raw_url or not isinstance(raw_url, str):
        return {
            "is_valid": False,
            "error": "URL cannot be empty.",
            "url": raw_url,
            "security_blocked": True
        }

    trimmed = raw_url.strip()
    # Normalize prefix if scheme is omitted
    if not trimmed.startswith(("http://", "https://")):
        if "://" in trimmed:
            scheme = trimmed.split("://")[0]
            return {
                "is_valid": False,
                "error": f"Unsupported protocol '{scheme}://'. Only HTTP and HTTPS are permitted.",
                "url": trimmed,
                "security_blocked": True
            }
        trimmed = "https://" + trimmed

    try:
        parsed = urlparse(trimmed)
    except Exception as e:
        return {
            "is_valid": False,
            "error": f"Invalid URL syntax: {str(e)}",
            "url": trimmed,
            "security_blocked": True
        }

    if parsed.scheme.lower() not in ("http", "https"):
        return {
            "is_valid": False,
            "error": f"Unsupported protocol '{parsed.scheme}://'. Only HTTP and HTTPS are permitted.",
            "url": trimmed,
            "security_blocked": True
        }

    hostname = parsed.hostname
    if not hostname:
        return {
            "is_valid": False,
            "error": "Target URL must contain a valid hostname.",
            "url": trimmed,
            "security_blocked": True
        }

    # 1. Check hostname pattern denylist
    hostname_lower = hostname.lower()
    for pat in BLOCKED_HOSTNAME_PATTERNS:
        if re.match(pat, hostname_lower):
            return {
                "is_valid": False,
                "error": f"Target blocked by URL security policy: access to '{hostname}' is restricted.",
                "url": trimmed,
                "hostname": hostname,
                "security_blocked": True
            }

    # 2. If hostname is already an IP, test directly
    is_priv, priv_reason = is_ip_address_private(hostname)
    if is_priv:
        return {
            "is_valid": False,
            "error": f"Target blocked by URL security policy: {priv_reason}.",
            "url": trimmed,
            "hostname": hostname,
            "security_blocked": True
        }

    # 3. DNS Resolution with SSRF protection
    resolved_ips = []
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addr_info = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
        for item in addr_info:
            ip = item[4][0]
            if ip not in resolved_ips:
                resolved_ips.append(ip)
    except socket.gaierror as e:
        return {
            "is_valid": False,
            "error": f"Hostname resolution failed for '{hostname}': {str(e)}",
            "url": trimmed,
            "hostname": hostname,
            "security_blocked": False,
            "dns_failed": True
        }
    except Exception as e:
        return {
            "is_valid": False,
            "error": f"DNS lookup error: {str(e)}",
            "url": trimmed,
            "hostname": hostname,
            "security_blocked": False
        }

    # Verify none of the resolved IPs belong to private/internal ranges
    for ip in resolved_ips:
        is_priv, priv_reason = is_ip_address_private(ip)
        if is_priv:
            return {
                "is_valid": False,
                "error": f"Target blocked by URL security policy: '{hostname}' resolved to private IP {ip} ({priv_reason}).",
                "url": trimmed,
                "hostname": hostname,
                "resolved_ip": ip,
                "security_blocked": True
            }

    return {
        "is_valid": True,
        "normalized_url": trimmed,
        "scheme": parsed.scheme.lower(),
        "hostname": hostname,
        "port": parsed.port or (443 if parsed.scheme == "https" else 80),
        "path": parsed.path or "/",
        "resolved_ips": resolved_ips,
        "primary_ip": resolved_ips[0] if resolved_ips else None,
        "security_blocked": False
    }
