"""Cryptographic SHA-256 MCP tool-schema pinning & rug-pull guard (Gate V3.4)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class MCPPinError(RuntimeError):
    """Raised when a remote/local MCP server mutates its tool definitions or violates mcp-lock.json."""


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


def verify_mcp_lock(
    *,
    server_name: str,
    observed_tools: list[dict[str, Any]],
    lock_path: Path | str = Path("mcp-lock.json"),
) -> str:
    """Fail-closed verification against pinned SHA-256 hash and allowed tool whitelist."""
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
    return observed_sha
