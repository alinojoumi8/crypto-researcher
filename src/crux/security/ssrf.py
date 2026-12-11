"""SSRF & HTTP redirect denial guard for the Read-Only Data Proxy (Gate V3.3)."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

import httpx


class ProxySecurityError(RuntimeError):
    """Raised whenever an outbound request violates SSRF, host allow-list, or redirect policies."""


def _is_forbidden_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_https_url(url: str, *, allow_hosts: set[str], resolve_dns: bool = True) -> str:
    """Validate HTTPS scheme, exact host allow-list, and reject private/link-local/metadata IPs."""
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ProxySecurityError(f"Only https:// URLs permitted; rejected scheme: {parsed.scheme!r}")
    if parsed.username or parsed.password:
        raise ProxySecurityError("Embedded URL credentials are forbidden")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ProxySecurityError("URL missing hostname")
    if host not in allow_hosts:
        raise ProxySecurityError(f"Host {host!r} is not in allow_hosts")

    # Reject literal forbidden IP hosts immediately
    try:
        if _is_forbidden_ip(host):
            raise ProxySecurityError(f"Forbidden IP literal host: {host}")
    except ValueError:
        pass

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ProxySecurityError(f"DNS resolution failed for {host}: {exc}") from exc
        for _, _, _, _, sockaddr in infos:
            ip_str = str(sockaddr[0])
            if _is_forbidden_ip(ip_str):
                raise ProxySecurityError(f"SSRF blocked: {host} resolved to forbidden IP {ip_str}")

    return url


async def safe_http_get(
    url: str,
    *,
    allow_hosts: set[str],
    headers: dict[str, str] | None = None,
    params: dict[str, str] | None = None,
    timeout_s: float = 20.0,
) -> httpx.Response:
    """Perform an SSRF-checked HTTPS GET with redirects strictly disabled."""
    validate_public_https_url(url, allow_hosts=allow_hosts)
    async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
        resp = await client.get(url, headers=headers, params=params)
    if 300 <= resp.status_code < 400:
        raise ProxySecurityError(f"Blocked HTTP redirect ({resp.status_code}) from {url}")
    return resp


async def safe_http_post(
    url: str,
    *,
    allow_hosts: set[str],
    json_body: dict | list,
    headers: dict[str, str] | None = None,
    timeout_s: float = 20.0,
) -> httpx.Response:
    """Perform an SSRF-checked HTTPS POST with redirects strictly disabled."""
    validate_public_https_url(url, allow_hosts=allow_hosts)
    async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
        resp = await client.post(url, json=json_body, headers=headers)
    if 300 <= resp.status_code < 400:
        raise ProxySecurityError(f"Blocked HTTP redirect ({resp.status_code}) from {url}")
    return resp
