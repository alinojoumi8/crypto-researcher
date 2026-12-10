"""Read-only market microstructure, multi-venue orderbook, DEX quote, and wash-volume client helpers (Gates V2.3, V2.4)."""

from __future__ import annotations

import asyncio
from decimal import ROUND_HALF_EVEN, Decimal

from .transport import is_sandbox_mode, proxy_aware_get, proxy_aware_post

# Canonical USDC addresses used as DEX sell-quote destination across supported chains
_USDC_BY_CHAIN: dict[str, tuple[str, int, str]] = {
    "eip155:1": ("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6, "ethereum"),
    "eip155:42161": ("0xaf88d065e77c8cC2239327C5EDb3A432268e5831", 6, "arbitrum"),
    "eip155:10": ("0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", 6, "optimism"),
    "eip155:8453": ("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6, "base"),
}
SOLANA_USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


async def fetch_hyperliquid_l2_book(coin: str) -> tuple[list[tuple[Decimal, Decimal]], list[tuple[Decimal, Decimal]], bytes]:
    resp = await proxy_aware_post(
        "https://api.hyperliquid.xyz/info",
        allow_hosts={"api.hyperliquid.xyz"},
        json_body={"type": "l2Book", "coin": coin},
    )
    if resp.status_code != 200 or not isinstance(resp.data, dict):
        raise RuntimeError(f"Hyperliquid l2Book HTTP {resp.status_code} for {coin}")
    levels = resp.data.get("levels")
    if not isinstance(levels, list) or len(levels) < 2 or not levels[0] or not levels[1]:
        raise RuntimeError(f"Hyperliquid l2Book returned empty/malformed levels for {coin}")
    bids = [(Decimal(str(lvl["px"])), Decimal(str(lvl["sz"]))) for lvl in levels[0] if isinstance(lvl, dict) and "px" in lvl and "sz" in lvl]
    asks = [(Decimal(str(lvl["px"])), Decimal(str(lvl["sz"]))) for lvl in levels[1] if isinstance(lvl, dict) and "px" in lvl and "sz" in lvl]
    if not bids or not asks:
        raise RuntimeError(f"Hyperliquid l2Book has empty bids/asks for {coin}")
    return bids, asks, resp.content


async def fetch_hyperliquid_funding_and_oi(coin: str) -> dict[str, str] | None:
    """Fetch keyless Hyperliquid live perpetual funding rate (8h bps) and open interest USD."""
    try:
        resp = await proxy_aware_post(
            "https://api.hyperliquid.xyz/info",
            allow_hosts={"api.hyperliquid.xyz"},
            json_body={"type": "metaAndAssetCtxs"},
            timeout_s=12.0,
        )
        if resp.status_code != 200 or not isinstance(resp.data, list) or len(resp.data) < 2:
            return None
        universe = (resp.data[0] or {}).get("universe") or []
        ctxs = resp.data[1] or []
        target = coin.upper().strip()
        for idx, meta in enumerate(universe):
            if str(meta.get("name", "")).upper() == target and idx < len(ctxs):
                ctx = ctxs[idx]
                mark_px = Decimal(str(ctx.get("markPx") or ctx.get("midPx") or "0"))
                oi_coins = Decimal(str(ctx.get("openInterest") or "0"))
                funding_1h = Decimal(str(ctx.get("funding") or "0"))
                oi_usd = (oi_coins * mark_px).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
                # Hyperliquid reports hourly funding rate; normalize to 8h bps for cross-venue comparison
                funding_8h_bps = (funding_1h * Decimal("8") * Decimal("10000")).quantize(Decimal("0.01"))
                day_vol = Decimal(str(ctx.get("dayNtlVlm") or "0")).quantize(Decimal("0.01"))
                return {
                    "hl_mark_price_usd": str(mark_px.quantize(Decimal("0.0001"))),
                    "hl_open_interest_usd": str(oi_usd),
                    "hl_funding_8h_bps": str(funding_8h_bps),
                    "hl_day_volume_usd": str(day_vol),
                }
        return None
    except Exception:
        return None


async def fetch_binance_depth(symbol: str) -> tuple[list[tuple[Decimal, Decimal]], list[tuple[Decimal, Decimal]], bytes, int]:
    sym = symbol.replace("/", "").upper()
    resp = await proxy_aware_get(
        f"https://api.binance.com/api/v3/depth?symbol={sym}&limit=500",
        allow_hosts={"api.binance.com"},
    )
    if resp.status_code != 200 or not isinstance(resp.data, dict):
        return [], [], resp.content, resp.status_code
    bids = [(Decimal(str(p)), Decimal(str(q))) for p, q in resp.data.get("bids", [])]
    asks = [(Decimal(str(p)), Decimal(str(q))) for p, q in resp.data.get("asks", [])]
    return bids, asks, resp.content, resp.status_code


async def fetch_ccxt_fallback_orderbook(
    symbol: str,
) -> tuple[str, list[tuple[Decimal, Decimal]], list[tuple[Decimal, Decimal]], bytes] | None:
    """Multi-exchange public orderbook fallback via `ccxt` (OKX -> Bybit -> Kraken) when Binance lacks pair."""
    if is_sandbox_mode() or not symbol or "/" not in symbol:
        return None
    try:
        import json

        import ccxt  # type: ignore[import-untyped]
    except Exception:
        return None

    def _sync_fetch() -> tuple[str, list[tuple[Decimal, Decimal]], list[tuple[Decimal, Decimal]], bytes] | None:
        for ex_id in ("okx", "bybit", "kraken"):
            try:
                ex_cls = getattr(ccxt, ex_id, None)
                if ex_cls is None:
                    continue
                ex = ex_cls({"enableRateLimit": True, "timeout": 10000})
                ob = ex.fetch_order_book(symbol, limit=100)
                bids_raw = ob.get("bids") or []
                asks_raw = ob.get("asks") or []
                if bids_raw and asks_raw:
                    bids = [(Decimal(str(p)), Decimal(str(q))) for p, q in bids_raw]
                    asks = [(Decimal(str(p)), Decimal(str(q))) for p, q in asks_raw]
                    raw_bytes = json.dumps({"exchange": ex_id, "symbol": symbol, "bids": bids_raw[:20], "asks": asks_raw[:20]}).encode()
                    return f"ccxt_{ex_id}:{symbol}", bids, asks, raw_bytes
            except Exception:
                continue
        return None

    return await asyncio.to_thread(_sync_fetch)


async def fetch_btc_24h_delta_pct() -> float | None:
    """Fetch live BTC/USDT 24h percentage change for Tier-0 Stage 4 macro-beta suppression."""
    try:
        resp = await proxy_aware_get(
            "https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT",
            allow_hosts={"api.binance.com"},
            timeout_s=10.0,
        )
        if resp.status_code == 200 and isinstance(resp.data, dict) and resp.data.get("priceChangePercent") is not None:
            return float(resp.data["priceChangePercent"])
    except Exception:
        pass
    try:
        resp = await proxy_aware_post(
            "https://api.hyperliquid.xyz/info",
            allow_hosts={"api.hyperliquid.xyz"},
            json_body={"type": "metaAndAssetCtxs"},
            timeout_s=10.0,
        )
        if resp.status_code == 200 and isinstance(resp.data, list) and len(resp.data) >= 2:
            universe = (resp.data[0] or {}).get("universe") or []
            ctxs = resp.data[1] or []
            for idx, meta in enumerate(universe):
                if str(meta.get("name", "")).upper() == "BTC" and idx < len(ctxs):
                    prev = float(ctxs[idx].get("prevDayPx") or 0)
                    mark = float(ctxs[idx].get("markPx") or 0)
                    if prev > 0 and mark > 0:
                        return round(((mark - prev) / prev) * 100.0, 3)
    except Exception:
        pass
    return None


async def fetch_dex_sell_quotes(
    *,
    chain_id: str,
    token_address: str,
    decimals: int,
    mid_price_usd: Decimal,
) -> dict[str, str]:
    """Probe executable live DEX sell slippage for $50K and $250K via Jupiter (Solana) or KyberSwap (EVM)."""
    if mid_price_usd <= 0:
        return {}
    metrics: dict[str, str] = {}

    if chain_id == "solana:mainnet-beta":
        if token_address == SOLANA_USDC_MINT:
            return {}
        for label, usd_notional in (("50k", Decimal("50000")), ("250k", Decimal("250000"))):
            try:
                raw_in = int((usd_notional / mid_price_usd) * (Decimal(10) ** decimals))
                if raw_in <= 0:
                    continue
                resp = await proxy_aware_get(
                    "https://lite-api.jup.ag/swap/v1/quote",
                    allow_hosts={"lite-api.jup.ag"},
                    params={
                        "inputMint": token_address,
                        "outputMint": SOLANA_USDC_MINT,
                        "amount": str(raw_in),
                        "slippageBps": "500",
                    },
                    timeout_s=12.0,
                )
                if resp.status_code == 200 and isinstance(resp.data, dict):
                    out_raw = resp.data.get("outAmount")
                    pi_pct = resp.data.get("priceImpactPct")
                    if out_raw is not None:
                        actual_in_usd = (Decimal(raw_in) / (Decimal(10) ** decimals)) * mid_price_usd
                        out_usd = Decimal(str(out_raw)) / (Decimal(10) ** 6)
                        eff_bps = max(
                            Decimal("0"),
                            ((actual_in_usd - out_usd) / actual_in_usd) * Decimal("10000"),
                        ).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
                        metrics[f"dex_sell_impact_{label}_bps"] = str(eff_bps)
                        metrics["dex_quote_venue"] = "jupiter_v1"
                    elif pi_pct is not None:
                        eff_bps = abs(Decimal(str(pi_pct)) * Decimal("10000")).quantize(Decimal("0.1"))
                        metrics[f"dex_sell_impact_{label}_bps"] = str(eff_bps)
                        metrics["dex_quote_venue"] = "jupiter_v1"
            except Exception:
                continue
        return metrics

    if chain_id in _USDC_BY_CHAIN and token_address.startswith("0x"):
        usdc_addr, usdc_dec, kyber_chain = _USDC_BY_CHAIN[chain_id]
        if token_address.lower() == usdc_addr.lower():
            return {}
        for label, usd_notional in (("50k", Decimal("50000")), ("250k", Decimal("250000"))):
            try:
                raw_in = int((usd_notional / mid_price_usd) * (Decimal(10) ** decimals))
                if raw_in <= 0:
                    continue
                resp = await proxy_aware_get(
                    f"https://aggregator-api.kyberswap.com/{kyber_chain}/api/v1/routes",
                    allow_hosts={"aggregator-api.kyberswap.com"},
                    params={
                        "tokenIn": token_address,
                        "tokenOut": usdc_addr,
                        "amountIn": str(raw_in),
                    },
                    timeout_s=12.0,
                )
                if resp.status_code == 200 and isinstance(resp.data, dict):
                    summary = (resp.data.get("data") or {}).get("routeSummary") or {}
                    out_raw = summary.get("amountOut")
                    if out_raw is not None:
                        actual_in_usd = (Decimal(raw_in) / (Decimal(10) ** decimals)) * mid_price_usd
                        out_usd = Decimal(str(out_raw)) / (Decimal(10) ** usdc_dec)
                        eff_bps = max(
                            Decimal("0"),
                            ((actual_in_usd - out_usd) / actual_in_usd) * Decimal("10000"),
                        ).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
                        metrics[f"dex_sell_impact_{label}_bps"] = str(eff_bps)
                        metrics["dex_quote_venue"] = f"kyberswap_{kyber_chain}"
            except Exception:
                continue
    return metrics


_DEXSCREENER_CHAIN_ID: dict[str, str] = {
    "eip155:1": "ethereum",
    "eip155:42161": "arbitrum",
    "eip155:10": "optimism",
    "eip155:8453": "base",
    "solana:mainnet-beta": "solana",
}


async def fetch_dexscreener_wash_metrics(token_address: str, *, chain_id: str | None = None) -> dict[str, str]:
    """Inspect live DEX pool liquidity, FDV, and 24h volume-to-liquidity ratio filtered to the asset's chain (V2.4)."""
    if not token_address or token_address.startswith("native:"):
        return {}
    try:
        resp = await proxy_aware_get(
            f"https://api.dexscreener.com/latest/dex/tokens/{token_address}",
            allow_hosts={"api.dexscreener.com"},
            timeout_s=12.0,
        )
        if resp.status_code != 200 or not isinstance(resp.data, dict):
            return {}
        pairs = resp.data.get("pairs") or []
        if chain_id and chain_id in _DEXSCREENER_CHAIN_ID:
            target_ds_chain = _DEXSCREENER_CHAIN_ID[chain_id]
            chain_pairs = [p for p in pairs if str(p.get("chainId", "")).lower() == target_ds_chain]
            if chain_pairs:
                pairs = chain_pairs
        if not pairs:
            return {}
        best = max(pairs, key=lambda p: float((p.get("liquidity") or {}).get("usd") or 0.0))
        liq_usd = Decimal(str((best.get("liquidity") or {}).get("usd") or 0)).quantize(Decimal("0.01"))
        vol_24h = Decimal(str((best.get("volume") or {}).get("h24") or 0)).quantize(Decimal("0.01"))
        fdv = best.get("fdv")
        out: dict[str, str] = {
            "dex_top_pool_liquidity_usd": str(liq_usd),
            "dex_top_pool_vol_24h_usd": str(vol_24h),
        }
        if fdv is not None and float(fdv) > 0:
            out["fdv_usd"] = str(Decimal(str(fdv)).quantize(Decimal("0.01")))
        if liq_usd > 0:
            ratio = (vol_24h / liq_usd).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
            out["dex_vol_to_liquidity_ratio"] = str(ratio)
        return out
    except Exception:
        return {}


async def fetch_binance_historical_return_bps(symbol: str, *, days: int = 30) -> Decimal | None:
    """Compute exact Decimal return in basis points over `days` closed daily candles on Binance."""
    clean = symbol.strip().upper().replace("/", "")
    if clean and not clean.endswith(("USDT", "USDC", "BTC", "ETH")):
        clean = f"{clean}USDT"
    limit = max(3, min(days + 2, 180))
    resp = await proxy_aware_get(
        f"https://api.binance.com/api/v3/klines?symbol={clean}&interval=1d&limit={limit}",
        allow_hosts={"api.binance.com"},
        timeout_s=12.0,
    )
    if resp.status_code != 200 or not isinstance(resp.data, list) or len(resp.data) < 3:
        return None
    # Drop the final in-progress daily candle so both endpoints are closed bars
    closed = resp.data[:-1]
    open_close = Decimal(str(closed[0][4]))
    latest_close = Decimal(str(closed[-1][4]))
    if open_close <= 0:
        return None
    ret_bps = ((latest_close - open_close) / open_close) * Decimal("10000")
    return ret_bps.quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
