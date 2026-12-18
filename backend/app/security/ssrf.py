from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "postgres",
    "redis",
    "backend",
    "frontend",
    "worker",
    "scheduler",
    "browser-worker",
    "ollama",
    "nginx",
    "host.docker.internal",
}

CLOUD_METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("169.254.170.2"),
    ipaddress.ip_address("fd00:ec2::254"),
}


class SSRFError(ValueError):
    """Raised when a URL fails SSRF safety validation."""


def is_ip_blocked(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if ip in CLOUD_METADATA_IPS:
        return True
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True
    # IPv4-mapped IPv6 addresses
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return is_ip_blocked(str(ip.ipv4_mapped))
    return False


def validate_public_url(url: str, *, resolve_dns: bool = True) -> str:
    """Validate URL scheme, hostname, and resolved IP addresses against SSRF."""
    if not url or not isinstance(url, str):
        raise SSRFError("URL is required.")

    raw = url.strip()
    if len(raw) > 2048:
        raise SSRFError("URL exceeds maximum allowed length (2048 characters).")

    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        raise SSRFError("Only http:// and https:// URLs are permitted.")

    if not parsed.hostname:
        raise SSRFError("URL must include a valid hostname.")

    if parsed.username or parsed.password:
        raise SSRFError("Embedded credentials in URLs are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".internal") or hostname.endswith(".local"):
        raise SSRFError(f"Destination hostname '{hostname}' is blocked by SSRF policy.")

    # Direct IP literal check
    is_ip_literal = False
    try:
        ipaddress.ip_address(hostname)
        is_ip_literal = True
    except ValueError:
        is_ip_literal = False

    if is_ip_literal:
        if is_ip_blocked(hostname):
            raise SSRFError(f"Destination IP '{hostname}' is in a private or restricted network range.")
        return raw

    # Require at least one dot for public domains
    if "." not in hostname:
        raise SSRFError(f"Destination hostname '{hostname}' is not a public domain.")

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise SSRFError(f"Could not resolve hostname '{hostname}': {exc}") from exc

        if not infos:
            raise SSRFError(f"No DNS records resolved for '{hostname}'.")

        for info in infos:
            ip_addr = info[4][0]
            if is_ip_blocked(ip_addr):
                raise SSRFError(
                    f"Destination '{hostname}' resolves to restricted IP '{ip_addr}' and is blocked."
                )

    return raw
