"""External Read-Only Data Proxy (FastAPI — holds API keys outside agent sandbox, Gate V3.1/V3.3).

Physically separates:
- `/deterministic/*` (PRX_D): structured on-chain, market, fundamental, x402-guarded, and optional Tradoor read-only endpoints.
- `/narrative/*` (PRX_N): quarantined untrusted text endpoints (returned pre-sanitized).
"""

from __future__ import annotations

import asyncio
import hashlib
import os
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from ..llm import load_local_env
from ..registry import ProtocolEntry
from ..schemas.identity import to_checksum_address
from ..security.quarantine import sanitize_untrusted_text
from ..security.ssrf import ProxySecurityError, safe_http_get, safe_http_post
from ..verifiers.evm_proxy_admin_audit import detect_rebasing_or_fot_traits
from .clients.tradoor_sidecar import TradoorBoundaryError, fetch_tradoor_sidecar_snapshot
from .x402_guard import X402PolicyError, X402SpendGuard

load_local_env()
app = FastAPI(title="Crux Read-Only Data Proxy", version="0.2.0")
_x402_guard = X402SpendGuard()
_x402_lock = asyncio.Lock()

DETERMINISTIC_ALLOW_HOSTS: set[str] = {
    "eth.llamarpc.com",
    "ethereum-rpc.publicnode.com",
    "arb1.arbitrum.io",
    "arbitrum-one-rpc.publicnode.com",
    "optimism-rpc.publicnode.com",
    "base-rpc.publicnode.com",
    "api.mainnet-beta.solana.com",
    "mainnet.helius-rpc.com",
    "api.helius.xyz",
    "api.llama.fi",
    "yields.llama.fi",
    "coins.llama.fi",
    "defillama-datasets.llama.fi",
    "api.hyperliquid.xyz",
    "stats-data.hyperliquid.xyz",
    "api.etherscan.io",
    "sourcify.dev",
    "api.safe.global",
    "safe-transaction-mainnet.safe.global",
    "safe-transaction-arbitrum.safe.global",
    "eth.hypersync.xyz",
    "arbitrum.hypersync.xyz",
    "optimism.hypersync.xyz",
    "base.hypersync.xyz",
    "api.github.com",
    "hub.snapshot.org",
    "api.tally.xyz",
    "gamma-api.polymarket.com",
    "clob.polymarket.com",
    "api.elections.kalshi.com",
    "lite-api.jup.ag",
    "quote-api.jup.ag",
    "aggregator-api.kyberswap.com",
    "api.dexscreener.com",
    "api.binance.com",
    "fapi.binance.com",
    "www.deribit.com",
}

DETERMINISTIC_POST_ALLOW_HOSTS: set[str] = {
    "api.hyperliquid.xyz",
    "hub.snapshot.org",
    "api.tally.xyz",
    "eth.hypersync.xyz",
    "arbitrum.hypersync.xyz",
    "base.hypersync.xyz",
    "optimism.hypersync.xyz",
    "polygon.hypersync.xyz",
}

NARRATIVE_ALLOW_HOSTS: set[str] = {
    "mcp.delphidigital.io",
    "governance.aave.com",
    "gov.uniswap.org",
    "research.lido.fi",
    "forum.arbitrum.foundation",
    "gov.optimism.io",
    "www.comp.xyz",
    "forum.sky.money",
    "gov.curve.finance",
    "gov.gmx.io",
    "discuss.ens.domains",
    "forum.balancer.fi",
    "forum.cow.fi",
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


class ProxyPostRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str
    json_body: dict[str, Any] | list[Any]


class EtherscanSourceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chain_id: int
    address: str


class SafeMultisigRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    safe_chain_slug: str
    address: str


class GitHubCommitsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repo: str = Field(..., pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    since: str


class X402FetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str
    quoted_usd: str = Field(default="0.01", description="Quoted micropayment amount in USD")


def _resolve_rpc_urls(chain_id: str) -> list[str]:
    mapping = {
        "eip155:1": [os.getenv("ALCHEMY_ETH_RPC_URL", ""), "https://ethereum-rpc.publicnode.com"],
        "eip155:42161": [os.getenv("ALCHEMY_ARB_RPC_URL", ""), "https://arbitrum-one-rpc.publicnode.com"],
        "eip155:10": [os.getenv("ALCHEMY_OP_RPC_URL", ""), "https://optimism-rpc.publicnode.com"],
        "eip155:8453": [os.getenv("ALCHEMY_BASE_RPC_URL", ""), "https://base-rpc.publicnode.com"],
        "solana:mainnet-beta": [os.getenv("HELIUS_SOLANA_RPC_URL", ""), "https://api.mainnet-beta.solana.com"],
    }
    if chain_id not in mapping:
        raise HTTPException(status_code=400, detail=f"Unsupported chain_id: {chain_id}")
    return [u.strip() for u in mapping[chain_id] if u and u.strip()]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "mode": "read_only_proxy"}


@app.post("/deterministic/rpc")
async def deterministic_rpc(req: RpcRequest) -> dict[str, Any]:
    """Read-only JSON-RPC pass-through blocking all transaction/signing methods (Gate V3.1)."""
    forbidden_prefixes = ("eth_send", "eth_sign", "personal_", "wallet_", "sendTransaction", "sendRawTransaction")
    if req.method.startswith(forbidden_prefixes):
        raise HTTPException(status_code=403, detail=f"Write/signing RPC method blocked: {req.method}")

    rpc_urls = _resolve_rpc_urls(req.chain_id)
    last_resp = None
    last_transport_err: str | None = None
    for rpc_url in rpc_urls:
        allowed = set(DETERMINISTIC_ALLOW_HOSTS)
        rpc_host = (urlparse(rpc_url).hostname or "").lower()
        if rpc_host.endswith(
            (".g.alchemy.com", ".helius-rpc.com", ".publicnode.com", ".llamarpc.com", ".arbitrum.io", ".solana.com")
        ):
            allowed.add(rpc_host)
        try:
            resp = await safe_http_post(
                rpc_url,
                allow_hosts=allowed,
                json_body={"jsonrpc": "2.0", "id": 1, "method": req.method, "params": req.params},
            )
        except ProxySecurityError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except httpx.HTTPError as exc:
            last_transport_err = f"{type(exc).__name__}"
            continue
        last_resp = resp
        if resp.status_code == 200:
            return {
                "status": "VERIFIED",
                "http_status": resp.status_code,
                "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
                "data": resp.json(),
            }

    if last_resp is None:
        if last_transport_err:
            return {
                "status": "UNVERIFIED",
                "http_status": 502,
                "failure_reason": f"All RPC candidates failed transport ({last_transport_err})",
                "raw_payload_sha256": hashlib.sha256(last_transport_err.encode()).hexdigest(),
            }
        raise HTTPException(status_code=502, detail="No RPC candidates available")
    return {
        "status": "UNVERIFIED",
        "http_status": last_resp.status_code,
        "failure_reason": f"Upstream RPC returned HTTP {last_resp.status_code}",
        "raw_payload_sha256": hashlib.sha256(last_resp.content).hexdigest(),
    }


@app.post("/deterministic/get")
async def deterministic_get(req: ProxyGetRequest) -> dict[str, Any]:
    """Read-only HTTPS GET against allow-listed deterministic market/fundamental APIs."""
    try:
        resp = await safe_http_get(req.url, allow_hosts=DETERMINISTIC_ALLOW_HOSTS)
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {
            "status": "UNVERIFIED",
            "http_status": 502,
            "failure_reason": f"Upstream GET transport error: {type(exc).__name__}",
            "raw_payload_sha256": hashlib.sha256(str(exc).encode()).hexdigest(),
        }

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


@app.post("/deterministic/post")
async def deterministic_post(req: ProxyPostRequest) -> dict[str, Any]:
    """Read-only HTTPS POST strictly limited to non-RPC structured APIs (blocks write-RPC smuggling)."""
    if isinstance(req.json_body, dict):
        method_val = str(req.json_body.get("method") or "")
        forbidden_prefixes = ("eth_send", "eth_sign", "personal_", "wallet_", "sendTransaction", "sendRawTransaction")
        if method_val.startswith(forbidden_prefixes):
            raise HTTPException(status_code=403, detail=f"Write/signing RPC method blocked on POST: {method_val}")
    post_headers: dict[str, str] = {"Accept": "application/json", "Content-Type": "application/json"}
    req_host = (urlparse(req.url).hostname or "").lower()
    if req_host.endswith(".hypersync.xyz"):
        if hs_tok := os.getenv("ENVIO_HYPERSYNC_TOKEN", "").strip():
            post_headers["Authorization"] = f"Bearer {hs_tok}"
    try:
        resp = await safe_http_post(
            req.url,
            allow_hosts=DETERMINISTIC_POST_ALLOW_HOSTS,
            json_body=req.json_body,
            headers=post_headers,
        )
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {
            "status": "UNVERIFIED",
            "http_status": 502,
            "failure_reason": f"Upstream POST transport error: {type(exc).__name__}",
            "raw_payload_sha256": hashlib.sha256(str(exc).encode()).hexdigest(),
        }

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


@app.post("/deterministic/etherscan")
async def deterministic_etherscan(req: EtherscanSourceRequest) -> dict[str, Any]:
    """Proxy-authenticated Etherscan API v2 contract source check (keeps ETHERSCAN_API_KEY outside sandbox)."""
    api_key = os.getenv("ETHERSCAN_API_KEY", "").strip()
    if not api_key:
        return {"status": "UNVERIFIED", "http_status": 503, "failure_reason": "no_key"}
    try:
        resp = await safe_http_get(
            "https://api.etherscan.io/v2/api",
            allow_hosts={"api.etherscan.io"},
            params={
                "chainid": str(req.chain_id),
                "module": "contract",
                "action": "getsourcecode",
                "address": to_checksum_address(req.address),
                "apikey": api_key,
            },
            timeout_s=15.0,
        )
    except (ProxySecurityError, ValueError) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {"status": "UNVERIFIED", "http_status": 502, "failure_reason": f"error:{type(exc).__name__}"}

    if resp.status_code != 200:
        return {"status": "UNVERIFIED", "http_status": resp.status_code, "failure_reason": f"http_{resp.status_code}"}
    data = resp.json()
    res = data.get("result")
    if isinstance(res, list) and res and isinstance(res[0], dict):
        cname = res[0].get("ContractName") or ""
        src = res[0].get("SourceCode") or ""
        abi = res[0].get("ABI") or ""
        comp = res[0].get("CompilerVersion") or None
        verified = bool(cname and src)
        return {
            "status": "VERIFIED" if verified else "UNVERIFIED",
            "http_status": 200,
            "data": {
                "verified": verified,
                "status": "verified" if verified else "unverified",
                "contract_name": cname or None,
                "compiler_version": comp,
                "source_tree_sha256": hashlib.sha256(src.encode("utf-8", errors="replace")).hexdigest() if src else None,
                "token_mechanics_trait": detect_rebasing_or_fot_traits(f"{src}\n{abi}") if verified else "unknown",
            },
        }
    return {"status": "UNVERIFIED", "http_status": 200, "failure_reason": f"api_status_{data.get('status')}"}


@app.post("/deterministic/safe")
async def deterministic_safe(req: SafeMultisigRequest) -> dict[str, Any]:
    """Proxy-authenticated Safe Transaction Service lookup (keeps SAFE_API_KEY outside sandbox)."""
    allowed_slugs = {"eth", "arb1", "oeth", "base"}
    if req.safe_chain_slug not in allowed_slugs:
        raise HTTPException(status_code=400, detail=f"Unsupported safe_chain_slug: {req.safe_chain_slug}")
    try:
        addr = to_checksum_address(req.address)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    safe_key = os.getenv("SAFE_API_KEY", "").strip()
    headers = {"Accept": "application/json"}
    if safe_key:
        headers["Authorization"] = f"Bearer {safe_key}"
    endpoints = [
        (f"https://api.safe.global/tx-service/{req.safe_chain_slug}/api/v1/safes/{addr}", "api.safe.global"),
        (
            f"https://safe-transaction-mainnet.safe.global/api/v1/safes/{addr}",
            "safe-transaction-mainnet.safe.global",
        ),
    ]
    for base_url, host in endpoints:
        if req.safe_chain_slug != "eth" and "mainnet" in host:
            continue
        try:
            resp = await safe_http_get(f"{base_url}/", allow_hosts={host}, headers=headers, timeout_s=10.0)
            if resp.status_code == 200:
                info = resp.json()
                owners_val = info.get("owners")
                threshold_val = info.get("threshold")
                if isinstance(owners_val, list) and isinstance(threshold_val, int) and not isinstance(threshold_val, bool):
                    pending_count: int | None = None
                    try:
                        q_resp = await safe_http_get(
                            f"{base_url}/multisig-transactions/",
                            allow_hosts={host},
                            headers=headers,
                            params={"executed": "false", "limit": "10"},
                            timeout_s=8.0,
                        )
                        if q_resp.status_code == 200:
                            q_data = q_resp.json()
                            pending_count = int(q_data.get("count", len(q_data.get("results") or [])))
                    except Exception:
                        pending_count = None
                    mods_val = info.get("modules")
                    return {
                        "status": "VERIFIED",
                        "http_status": 200,
                        "data": {
                            "owners_count": len(owners_val),
                            "threshold": threshold_val,
                            "modules_count": len(mods_val) if isinstance(mods_val, list) else None,
                            "pending_tx_count": pending_count,
                            "source": "safe_tx_service_api_proxy",
                        },
                    }
            elif resp.status_code == 404:
                return {"status": "UNVERIFIED", "http_status": 404, "failure_reason": "not_a_safe"}
        except Exception:
            continue
    return {"status": "UNVERIFIED", "http_status": 502, "failure_reason": "safe_api_unavailable"}


@app.post("/deterministic/github")
async def deterministic_github(req: GitHubCommitsRequest) -> dict[str, Any]:
    """Proxy-authenticated public GitHub commits read (verifies repo is public before using GITHUB_TOKEN)."""
    base_headers = {"Accept": "application/vnd.github+json", "User-Agent": "crux-researcher/0.2"}
    # Gate V3.1/V3.3: Require explicit unauthenticated proof that repository is public before attaching
    # GITHUB_TOKEN so a sandbox caller can NEVER exfiltrate a private repository during an outage or rate limit.
    try:
        meta_resp = await safe_http_get(
            f"https://api.github.com/repos/{req.repo}",
            allow_hosts={"api.github.com"},
            headers=base_headers,
            timeout_s=10.0,
        )
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {
            "status": "UNVERIFIED",
            "http_status": 502,
            "failure_reason": f"public_visibility_check_failed:{type(exc).__name__}",
        }

    if meta_resp.status_code == 404:
        raise HTTPException(status_code=403, detail=f"Repository not publicly accessible: {req.repo}")
    if meta_resp.status_code != 200:
        return {
            "status": "UNVERIFIED",
            "http_status": meta_resp.status_code,
            "failure_reason": f"public_visibility_unverified_http_{meta_resp.status_code}",
        }
    try:
        meta_json = meta_resp.json()
    except ValueError:
        return {
            "status": "UNVERIFIED",
            "http_status": 502,
            "failure_reason": "public_visibility_invalid_json",
        }
    if not isinstance(meta_json, dict) or meta_json.get("private") is not False:
        raise HTTPException(status_code=403, detail=f"Private or non-public GitHub repository blocked: {req.repo}")

    headers = dict(base_headers)
    if tok := os.getenv("GITHUB_TOKEN", "").strip():
        headers["Authorization"] = f"Bearer {tok}"
    try:
        resp = await safe_http_get(
            f"https://api.github.com/repos/{req.repo}/commits",
            allow_hosts={"api.github.com"},
            headers=headers,
            params={"since": req.since, "per_page": "100"},
            timeout_s=15.0,
        )
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {"status": "UNVERIFIED", "http_status": 502, "failure_reason": f"error:{type(exc).__name__}"}

    if resp.status_code != 200:
        return {"status": "UNVERIFIED", "http_status": resp.status_code, "failure_reason": f"http_{resp.status_code}"}
    return {
        "status": "VERIFIED",
        "http_status": 200,
        "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        "data": resp.json(),
    }


@app.post("/deterministic/x402")
async def deterministic_x402(req: X402FetchRequest) -> dict[str, Any]:
    """Proxy-isolated x402 micro-payment policy gate (Gate V3.1/V6.1 — validates without debit when disabled)."""
    now = datetime.now(timezone.utc)
    try:
        host, amt, _day_key, spent_today, _ts = _x402_guard.validate_policy(
            url=req.url,
            demanded_usd=req.quoted_usd,
            now=now,
        )
    except (X402PolicyError, ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    # Fail closed without debiting budget unless an isolated external proxy signer is explicitly provisioned
    if os.getenv("CRUX_X402_SIGNER_ENABLED", "").strip() != "1":
        return {
            "status": "UNVERIFIED",
            "http_status": 402,
            "policy_authorized": True,
            "vendor_host": host,
            "quoted_usd": str(amt),
            "daily_spent_after_usd": str(spent_today),
            "remaining_wallet_usd": str(_x402_guard._wallet_remaining),
            "failure_reason": "x402 policy passed caps, but proxy micro-wallet signing is disabled (Gate V3.1 fail-closed)",
        }

    async with _x402_lock:
        try:
            _x402_guard.validate_policy(url=req.url, demanded_usd=amt, now=now)
        except (X402PolicyError, ValueError, ArithmeticError) as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        try:
            resp = await safe_http_get(req.url, allow_hosts=set(_x402_guard.allow_hosts))
        except ProxySecurityError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if resp.status_code != 200:
            return {
                "status": "UNVERIFIED",
                "http_status": resp.status_code,
                "failure_reason": f"x402 upstream returned HTTP {resp.status_code}",
            }
        auth = _x402_guard.authorize_payment(url=req.url, demanded_usd=amt, now=now)
    return {
        "status": "VERIFIED",
        "http_status": 200,
        "daily_spent_after_usd": str(auth.daily_spent_after_usd),
        "remaining_wallet_usd": str(auth.wallet_remaining_usd),
        "raw_payload_sha256": hashlib.sha256(resp.content).hexdigest(),
        "data": resp.json(),
    }


@app.get("/deterministic/tradoor/{route:path}")
async def deterministic_tradoor(route: str, slug: str = Query("hyperliquid")) -> dict[str, Any]:
    """Optional unmodified Tradoor read-only sidecar route (Gate A6 — blocks all write routes)."""
    entry = ProtocolEntry(
        slug=slug,
        name=slug,
        category="sidecar",
        tier="major_l1",
        chain_id="hyperliquid:l1",
        token_address="native:HYPE",
    )
    try:
        rcpt = await fetch_tradoor_sidecar_snapshot(entry=entry, route=f"/{route.lstrip('/')}")
    except TradoorBoundaryError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return rcpt.model_dump(mode="json")


@app.post("/narrative/fetch")
async def narrative_fetch(req: ProxyGetRequest) -> dict[str, Any]:
    """Quarantined narrative fetcher — always returns sanitized UNTRUSTED_NARRATIVE payload."""
    try:
        resp = await safe_http_get(req.url, allow_hosts=NARRATIVE_ALLOW_HOSTS)
    except ProxySecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        return {
            "status": "UNVERIFIED",
            "http_status": 502,
            "failure_reason": f"Narrative upstream transport error: {type(exc).__name__}",
        }

    if resp.status_code >= 400:
        return {
            "status": "UNVERIFIED",
            "http_status": resp.status_code,
            "failure_reason": f"Narrative upstream returned HTTP {resp.status_code}",
        }
    sanitized = sanitize_untrusted_text(resp.text, source_id=req.url)
    return {"status": "VERIFIED", "narrative": sanitized.model_dump()}
