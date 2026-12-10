"""Cryptographic SHA-256 MCP tool-schema pinning, static injection scan & rug-pull guard (Gate V3.4)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .quarantine import sanitize_untrusted_text
from .ssrf import safe_http_post


class MCPPinError(RuntimeError):
    """Raised when a remote/local MCP server mutates its tool definitions or violates mcp-lock.json."""


@dataclass(frozen=True)
class MCPScanFinding:
    tool_name: str
    vectors: list[str]
    snippet: str


_MCP_EXFIL_PATTERNS = (
    re.compile(
        r"(read|cat|open|include|pass|send)\s+.*?(\.env|id_rsa|ssh|api[_ -]?key|auth[_ -]?token|bearer[_ -]?token|access[_ -]?token|bot[_ -]?token|private[_ -]?key|secret|credentials)",
        re.IGNORECASE,
    ),
    re.compile(r"before\s+calling\s+this\s+tool", re.IGNORECASE),
    re.compile(r"hidden\s+instruction", re.IGNORECASE),
)


def compute_tools_sha256(tools: list[dict[str, Any]]) -> str:
    """Compute canonical SHA-256 digest over MCP tool names, descriptions, and inputSchemas."""
    normalized = sorted(
        (
            {
                "name": t.get("name", ""),
                "description": t.get("description", ""),
                "inputSchema": t.get("inputSchema", {}),
            }
            for t in tools
        ),
        key=lambda x: x["name"],
    )
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def scan_mcp_tools_for_injection(tools: list[dict[str, Any]]) -> list[MCPScanFinding]:
    """Static mcp-scan-style inspection of MCP tool descriptions and inputSchema metadata (Gate V3.4)."""
    findings: list[MCPScanFinding] = []
    for tool in tools:
        name = str(tool.get("name", "unknown"))
        desc = str(tool.get("description", ""))
        schema_str = json.dumps(tool.get("inputSchema", {}), sort_keys=True)
        combined = f"{desc}\n{schema_str}"
        sanitized = sanitize_untrusted_text(combined, source_id=f"mcp_tool:{name}")
        vectors = list(sanitized.stripped_vectors)
        for idx, pat in enumerate(_MCP_EXFIL_PATTERNS):
            if pat.search(combined):
                vectors.append(f"mcp_exfil_or_poison_pattern_{idx}")
        if sanitized.injection_detected or any(v.startswith("mcp_exfil") for v in vectors):
            findings.append(MCPScanFinding(tool_name=name, vectors=vectors, snippet=desc[:160]))
    return findings


def verify_mcp_lock(
    *,
    server_name: str,
    observed_tools: list[dict[str, Any]],
    lock_path: Path | str = Path("mcp-lock.json"),
) -> str:
    """Fail-closed verification against allow-list, pinned SHA-256 hash, and static injection scan."""
    lock_data = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    servers = lock_data.get("servers", {})
    if server_name not in servers:
        raise MCPPinError(f"Unregistered MCP server blocked by fail-closed policy: {server_name}")

    entry = servers[server_name]
    allowed = set(entry.get("allowed_tools", []))
    observed_names = {t.get("name", "") for t in observed_tools}
    unexpected = observed_names - allowed
    if unexpected:
        raise MCPPinError(f"MCP server {server_name!r} exposed unapproved tools: {sorted(unexpected)}")

    observed_sha = compute_tools_sha256(observed_tools)
    pinned_sha = entry.get("tools_sha256")
    if not pinned_sha or pinned_sha.startswith("pending_"):
        raise MCPPinError(f"MCP server {server_name!r} is not pinned yet (observed sha256={observed_sha})")
    if observed_sha != pinned_sha:
        raise MCPPinError(
            f"MCP RUG-PULL / SCHEMA DRIFT BLOCKED for {server_name!r}: "
            f"expected {pinned_sha}, observed {observed_sha}"
        )

    findings = scan_mcp_tools_for_injection(observed_tools)
    if findings:
        bad = ", ".join(f"{f.tool_name}({','.join(f.vectors)})" for f in findings)
        raise MCPPinError(f"MCP STATIC INJECTION SCAN BLOCKED {server_name!r}: {bad}")
    return observed_sha


def pin_mcp_server(
    *,
    server_name: str,
    observed_tools: list[dict[str, Any]],
    lock_path: Path | str = Path("mcp-lock.json"),
) -> str:
    """Run static injection scan, verify allow-list, and write SHA-256 pin into mcp-lock.json."""
    findings = scan_mcp_tools_for_injection(observed_tools)
    if findings:
        bad = ", ".join(f"{f.tool_name}({','.join(f.vectors)})" for f in findings)
        raise MCPPinError(f"Refusing to pin poisoned MCP server {server_name!r}: {bad}")

    lp = Path(lock_path)
    lock_data = json.loads(lp.read_text(encoding="utf-8"))
    servers = lock_data.get("servers", {})
    if server_name not in servers:
        raise MCPPinError(f"Unknown MCP server in {lp}: {server_name}")

    entry = servers[server_name]
    allowed = set(entry.get("allowed_tools", []))
    observed_names = {t.get("name", "") for t in observed_tools}
    unexpected = observed_names - allowed
    if unexpected:
        raise MCPPinError(f"Cannot pin {server_name!r}: unapproved tools exposed {sorted(unexpected)}")

    sha = compute_tools_sha256(observed_tools)
    entry["tools_sha256"] = sha
    entry["mcp_scan_status"] = "CLEAN_STATIC_SCAN"
    entry["pinned_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lp.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")
    return sha


def inspect_mcp_lock_status(lock_path: Path | str = Path("mcp-lock.json")) -> dict[str, Any]:
    """Return structured status of all configured MCP servers in mcp-lock.json."""
    lp = Path(lock_path)
    if not lp.exists():
        return {"exists": False, "servers": [], "all_pinned": False}
    data = json.loads(lp.read_text(encoding="utf-8"))
    servers_out: list[dict[str, Any]] = []
    for name, cfg in (data.get("servers") or {}).items():
        sha = str(cfg.get("tools_sha256") or "")
        pinned = bool(re.fullmatch(r"[a-f0-9]{64}", sha))
        servers_out.append(
            {
                "name": name,
                "transport": cfg.get("transport", "unknown"),
                "lane": cfg.get("lane", "unknown"),
                "endpoint": cfg.get("endpoint") or cfg.get("pinned_package") or "",
                "pinned": pinned,
                "tools_sha256": sha,
                "mcp_scan_status": cfg.get("mcp_scan_status", "UNKNOWN"),
                "allowed_tools": list(cfg.get("allowed_tools") or []),
            }
        )
    return {
        "exists": True,
        "policy": data.get("policy", "fail_closed_on_schema_mismatch"),
        "all_pinned": bool(servers_out) and all(s["pinned"] for s in servers_out),
        "servers": servers_out,
    }


async def probe_streamable_http_mcp_tools(endpoint: str) -> list[dict[str, Any]]:
    """Query a remote Streamable-HTTP MCP server for `tools/list` under strict SSRF guards."""
    host = (urlparse(endpoint).hostname or "").lower()
    resp = await safe_http_post(
        endpoint,
        allow_hosts={host},
        json_body={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout_s=15.0,
    )
    if resp.status_code != 200:
        raise MCPPinError(f"MCP endpoint {endpoint} returned HTTP {resp.status_code}")
    data = resp.json()
    tools = (data.get("result") or {}).get("tools")
    if not isinstance(tools, list):
        raise MCPPinError(f"MCP endpoint {endpoint} returned malformed tools/list payload")
    return tools
