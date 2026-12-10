"""Read-only DefiLlama Free fundamentals client (TVL, fees, revenue, token price, yields, and 402 emissions probe)."""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from .transport import TransportResponse, proxy_aware_get

_DEFILLAMA_CHAIN_PREFIX: dict[str, str] = {
    "eip155:1": "ethereum",
    "eip155:42161": "arbitrum",
    "eip155:10": "optimism",
    "eip155:8453": "base",
    "solana:mainnet-beta": "solana",
}


async def fetch_defillama_protocol_tvl(slug: str) -> TransportResponse:
    return await proxy_aware_get(
        f"https://api.llama.fi/protocol/{slug}",
        allow_hosts={"api.llama.fi"},
    )


async def fetch_defillama_fees_summary(slug: str, *, data_type: str = "dailyFees") -> TransportResponse:
    return await proxy_aware_get(
        f"https://api.llama.fi/summary/fees/{slug}",
        allow_hosts={"api.llama.fi"},
        params={"dataType": data_type},
    )


async def fetch_defillama_coin_price(chain_id: str, token_address: str) -> dict[str, Any] | None:
    """Query keyless `coins.llama.fi/prices/current/{chain}:{address}` for live USD price & decimals."""
    prefix = _DEFILLAMA_CHAIN_PREFIX.get(chain_id)
    if not prefix or not token_address or token_address.startswith("native:"):
        return None
    coin_key = f"{prefix}:{token_address}"
    try:
        resp = await proxy_aware_get(
            f"https://coins.llama.fi/prices/current/{coin_key}",
            allow_hosts={"coins.llama.fi"},
            timeout_s=12.0,
        )
        if resp.status_code != 200 or not isinstance(resp.data, dict):
            return None
        coins = resp.data.get("coins") or {}
        return coins.get(coin_key) or coins.get(coin_key.lower())
    except Exception:
        return None


async def fetch_defillama_protocol_yields_summary(slug: str) -> dict[str, str] | None:
    """Query keyless `yields.llama.fi/pools` and compute top-pool TVL & median APY for `slug`."""
    try:
        resp = await proxy_aware_get(
            "https://yields.llama.fi/pools",
            allow_hosts={"yields.llama.fi"},
            timeout_s=20.0,
        )
        if resp.status_code != 200 or not isinstance(resp.data, dict):
            return None
        pools = [
            p
            for p in (resp.data.get("data") or [])
            if str(p.get("project", "")).lower() == slug.lower() and float(p.get("tvlUsd") or 0) > 10_000
        ]
        if not pools:
            return None
        apys = sorted(Decimal(str(p.get("apy") or 0)) for p in pools if p.get("apy") is not None)
        median_apy = apys[len(apys) // 2].quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) if apys else Decimal("0.00")
        top_tvl = max(Decimal(str(p.get("tvlUsd") or 0)) for p in pools).quantize(Decimal("0.01"))
        return {
            "yield_pools_tracked": str(len(pools)),
            "yield_median_apy_pct": str(median_apy),
            "yield_largest_pool_tvl_usd": str(top_tvl),
        }
    except Exception:
        return None


async def probe_defillama_emissions(slug: str) -> TransportResponse:
    """Explicitly probe `/emissions` (fail-closed HTTP 402 on keyless tier per Gate V1.3/V6.3)."""
    return await proxy_aware_get(
        f"https://api.llama.fi/emission/{slug}",
        allow_hosts={"api.llama.fi"},
        timeout_s=10.0,
    )
