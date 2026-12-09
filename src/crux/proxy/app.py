"""External Read-Only Data Proxy (FastAPI — holds API keys outside agent sandbox, Gate V3.1/V3.3).

Physically separates:
- `/deterministic/*` (PRX_D): structured on-chain, market, and fundamental endpoints.
- `/narrative/*` (PRX_N): quarantined untrusted text endpoints (returned pre-sanitized).
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from ..llm import load_local_env
from ..security.quarantine import sanitize_untrusted_text
from ..security.ssrf import ProxySecurityError, safe_http_get, safe_http_post

load_local_env()
app = FastAPI(title="Crux Read-Only Data Proxy", version="0.1.0")

DETERMINISTIC_ALLOW_HOSTS: set[str] = {
    "eth.llamarpc.com",
    "ethereum-rpc.publicnode.com",
    "arb1.arbitrum.io",
    "arbitrum-one-rpc.publicnode.com",
    "api.mainnet-beta.solana.com",
    "mainnet.helius-rpc.com",
    "api.llama.fi",
    "yields.llama.fi",
    "coins.llama.fi",
    "api.hyperliquid.xyz",
    "api.etherscan.io",
    "sourcify.dev",
    "api.safe.global",
    "safe-transaction-mainnet.safe.global",
    "safe-transaction-arbitrum.safe.global",
    "eth.hypersync.xyz",
    "arbitrum.hypersync.xyz",
    "api.github.com",
    "hub.snapshot.org",
    "gamma-api.polymarket.com",
    "clob.polymarket.com",
    "api.elections.kalshi.com",
    "lite-api.jup.ag",
    "quote-api.jup.ag",
    "api.binance.com",
    "fapi.binance.com",
    "www.deribit.com",
}

NARRATIVE_ALLOW_HOSTS: set[str] = {
    "mcp.delphidigital.io",
    "governance.aave.com",
    "gov.uniswap.org",
    "research.lido.fi",
    "forum.arbitrum.foundation",
    "raw.githubusercontent.com",
}


class RpcRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chain_id: str
    method: str
    params: list[Any]


class ProxyGetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str


def _resolve_rpc_url(chain_id: str) -> str:
    mapping = {
        "eip155:1": os.getenv("ALCHEMY_ETH_RPC_URL", "https://ethereum-rpc.publicnode.com"),
        "eip155:42161": os.getenv("ALCHEMY_ARB_RPC_URL", "https://arbitrum-one-rpc.publicnode.com"),
        "solana:mainnet-beta": os.getenv("HELIUS_SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com"),
    }
    if chain_id not in mapping:
        raise HTTPException(status_code=400, detail=f"Unsupported chain_id: {chain_id}")
    return mapping[chain_id]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "mode": "read_only_proxy"}


@app.post("/deterministic/rpc")
async def deterministic_rpc(req: RpcRequest) -> dict[str, Any]:
    """Read-only JSON-RPC pass-through blocking all transaction/signing methods (Gate V3.1)."""
    forbidden_prefixes = ("eth_send", "eth_sign", "personal_", "wallet_", "sendTransaction", "sendRawTransaction")
    if req.method.startswith(forbidden_prefixes):
        raise HTTPException(status_code=403, detail=f"Write/signing RPC method blocked: {req.method}")

    rpc_url = _resolve_rpc_url(req.chain_id)
    allowed = set(DETERMINISTIC_ALLOW_HOSTS)
    # Allow user-configured Alchemy/Helius RPC hostname cleanly
    from urllib.parse import urlparse
    rpc_host = (urlparse(rpc_url).hostname or "").lower()
    if rpc_host.endswith((".g.alchemy.com", ".helius-rpc.com", ".publicnode.com", ".llamarpc.com", ".arbitrum.io", ".solana.com")):
        allowed.add(rpc_host)

    try:
        resp = await safe_http_post(
            rpc_url,
            allow_hosts=allowed,
            json_body={"jsonrpc": "2.0", "id": 1, "method": req.method, "params": req.params},
        )
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    if resp.status_code in {402, 429} or resp.status_code >= 500:
        return {
            "status": "UNVERIFIED",
            "http_status": resp.status_code,
            "failure_reason": f"Upstream RPC returned HTTP {resp.status_code}",
            "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        }
    return {
        "status": "VERIFIED",
        "http_status": resp.status_code,
        "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        "data": resp.json(),
    }


@app.post("/deterministic/get")
async def deterministic_get(req: ProxyGetRequest) -> dict[str, Any]:
    """Read-only HTTPS GET against allow-listed deterministic market/fundamental APIs."""
    try:
        resp = await safe_http_get(req.url, allow_hosts=DETERMINISTIC_ALLOW_HOSTS)
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    if resp.status_code in {402, 429} or resp.status_code >= 400:
        return {
            "status": "UNVERIFIED",
            "http_status": resp.status_code,
            "failure_reason": f"Upstream API returned HTTP {resp.status_code}",
            "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        }
    return {
        "status": "VERIFIED",
        "http_status": resp.status_code,
        "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        "data": resp.json(),
    }


@app.post("/narrative/fetch")
async def narrative_fetch(req: ProxyGetRequest) -> dict[str, Any]:
    """Quarantined narrative fetcher — always returns sanitized UNTRUSTED_NARRATIVE payload."""
    try:
        resp = await safe_http_get(req.url, allow_hosts=NARRATIVE_ALLOW_HOSTS)
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    if resp.status_code >= 400:
        return {
            "status": "UNVERIFIED",
            "http_status": resp.status_code,
            "failure_reason": f"Narrative upstream returned HTTP {resp.status_code}",
        }
    sanitized = sanitize_untrusted_text(resp.text, source_id=req.url)
    return {"status": "VERIFIED", "narrative": sanitized.model_dump()}
