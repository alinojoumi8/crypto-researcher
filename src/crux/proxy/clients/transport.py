"""Proxy-aware HTTP & JSON-RPC transport switching seamlessly between Host SSRF and Docker Sandbox Proxy (Gate V3.3).

When `CRUX_SANDBOX_MODE=1` (inside `--network=internal` Docker sandbox):
- ZERO direct internet connections are attempted.
- ZERO API keys are read from environment variables.
- Every read-only request routes strictly through `CRUX_PROXY_URL` (`http://data-proxy:8787`).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx

from ...security.ssrf import (
    ProxySecurityError,
    safe_http_get,
    safe_http_post,
    validate_public_https_url,
)

_FORBIDDEN_RPC_PREFIXES = ("eth_send", "eth_sign", "personal_", "wallet_", "sendTransaction", "sendRawTransaction")


@dataclass(frozen=True)
class TransportResponse:
    status_code: int
    content: bytes
    text: str
    data: Any
    source_host: str


def is_sandbox_mode() -> bool:
    return os.getenv("CRUX_SANDBOX_MODE", "").strip() == "1"


def get_proxy_url() -> str:
    return os.getenv("CRUX_PROXY_URL", "http://data-proxy:8787").strip().rstrip("/")


def _append_query_params(url: str, params: dict[str, str] | None) -> str:
    if not params:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}{urlencode(params)}"


async def proxy_aware_get(
    url: str,
    *,
    allow_hosts: set[str],
    headers: dict[str, str] | None = None,
    params: dict[str, str] | None = None,
    timeout_s: float = 20.0,
) -> TransportResponse:
    """Execute a read-only GET via data-proxy (sandbox mode) or SSRF-guarded direct HTTPS (host mode)."""
    full_url = _append_query_params(url, params)
    host = (urlparse(full_url).hostname or "").lower()

    if is_sandbox_mode():
        validate_public_https_url(full_url, allow_hosts=allow_hosts, resolve_dns=False)
        proxy_base = get_proxy_url()
        async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
            resp = await client.post(
                f"{proxy_base}/deterministic/get",
                json={"url": full_url},
            )
        if resp.status_code != 200:
            return TransportResponse(
                status_code=resp.status_code,
                content=resp.content,
                text=resp.text,
                data=None,
                source_host=f"proxy:{host}",
            )
        body = resp.json()
        upstream_status = int(body.get("http_status", 502))
        if body.get("status") != "VERIFIED":
            raw_bytes = json.dumps(body, sort_keys=True).encode("utf-8")
            return TransportResponse(
                status_code=upstream_status,
                content=raw_bytes,
                text=raw_bytes.decode("utf-8", errors="replace"),
                data=body.get("data"),
                source_host=f"proxy:{host}",
            )
        data = body.get("data")
        raw_bytes = json.dumps(data, sort_keys=True).encode("utf-8")
        return TransportResponse(
            status_code=upstream_status,
            content=raw_bytes,
            text=raw_bytes.decode("utf-8", errors="replace"),
            data=data,
            source_host=f"proxy:{host}",
        )

    resp = await safe_http_get(
        url,
        allow_hosts=allow_hosts,
        headers=headers,
        params=params,
        timeout_s=timeout_s,
    )
    parsed_data: Any = None
    if resp.content:
        try:
            parsed_data = resp.json()
        except Exception:
            parsed_data = None
    return TransportResponse(
        status_code=resp.status_code,
        content=resp.content,
        text=resp.text,
        data=parsed_data,
        source_host=host,
    )


async def proxy_aware_post(
    url: str,
    *,
    allow_hosts: set[str],
    json_body: dict[str, Any] | list[Any],
    headers: dict[str, str] | None = None,
    timeout_s: float = 20.0,
) -> TransportResponse:
    """Execute a read-only POST via data-proxy (sandbox mode) or SSRF-guarded direct HTTPS (host mode)."""
    host = (urlparse(url).hostname or "").lower()

    if is_sandbox_mode():
        validate_public_https_url(url, allow_hosts=allow_hosts, resolve_dns=False)
        proxy_base = get_proxy_url()
        async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
            resp = await client.post(
                f"{proxy_base}/deterministic/post",
                json={"url": url, "json_body": json_body},
            )
        if resp.status_code != 200:
            return TransportResponse(
                status_code=resp.status_code,
                content=resp.content,
                text=resp.text,
                data=None,
                source_host=f"proxy:{host}",
            )
        body = resp.json()
        upstream_status = int(body.get("http_status", 502))
        if body.get("status") != "VERIFIED":
            raw_bytes = json.dumps(body, sort_keys=True).encode("utf-8")
            return TransportResponse(
                status_code=upstream_status if upstream_status >= 400 else 502,
                content=raw_bytes,
                text=raw_bytes.decode("utf-8", errors="replace"),
                data=None,
                source_host=f"proxy:{host}",
            )
        data = body.get("data")
        raw_bytes = json.dumps(data, sort_keys=True).encode("utf-8")
        return TransportResponse(
            status_code=upstream_status,
            content=raw_bytes,
            text=raw_bytes.decode("utf-8", errors="replace"),
            data=data,
            source_host=f"proxy:{host}",
        )

    resp = await safe_http_post(
        url,
        allow_hosts=allow_hosts,
        json_body=json_body,
        headers=headers,
        timeout_s=timeout_s,
    )
    parsed_data: Any = None
    if resp.content:
        try:
            parsed_data = resp.json()
        except Exception:
            parsed_data = None
    return TransportResponse(
        status_code=resp.status_code,
        content=resp.content,
        text=resp.text,
        data=parsed_data,
        source_host=host,
    )


async def proxy_aware_rpc(
    *,
    chain_id: str,
    method: str,
    params: list[Any],
    direct_url: str | None = None,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    """Execute a read-only JSON-RPC call via data-proxy (sandbox) or direct RPC URL (host), blocking writes everywhere."""
    if method.startswith(_FORBIDDEN_RPC_PREFIXES):
        raise ProxySecurityError(f"Write/signing RPC method blocked (Gate V3.1): {method}")
    if is_sandbox_mode():
        proxy_base = get_proxy_url()
        async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
            resp = await client.post(
                f"{proxy_base}/deterministic/rpc",
                json={"chain_id": chain_id, "method": method, "params": params},
            )
        resp.raise_for_status()
        body = resp.json()
        if body.get("status") != "VERIFIED":
            raise RuntimeError(body.get("failure_reason") or f"Proxy RPC failed (HTTP {body.get('http_status')})")
        return dict(body.get("data") or {})

    if not direct_url:
        raise ValueError("direct_url is required when not running in CRUX_SANDBOX_MODE=1")
    host = (urlparse(direct_url).hostname or "").lower()
    resp = await safe_http_post(
        direct_url,
        allow_hosts={host},
        json_body={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        timeout_s=timeout_s,
    )
    resp.raise_for_status()
    return dict(resp.json())


async def proxy_aware_service_post(
    proxy_route: str,
    payload: dict[str, Any],
    *,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    """Call a proxy-authenticated deterministic endpoint (e.g., Etherscan/Safe/GitHub) inside sandbox mode."""
    proxy_base = get_proxy_url()
    route = "/" + proxy_route.lstrip("/")
    async with httpx.AsyncClient(follow_redirects=False, timeout=timeout_s) as client:
        resp = await client.post(f"{proxy_base}{route}", json=payload)
    if resp.status_code != 200:
        return {"status": "UNVERIFIED", "http_status": resp.status_code, "failure_reason": resp.text[:180]}
    return dict(resp.json())
