"""Live $0 OHLCV Mini-Chart & Mark-Price Fetcher (Hyperliquid Candles + DefiLlama Spot Fallback).

Hard Invariants:
- 100% Decimal arithmetic (ZERO float calls).
- Bounded in-memory TTL cache (120s for candles, 30s for live mark prices) so dashboard refreshes stay snappy.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from ..proxy.clients.transport import proxy_aware_get, proxy_aware_post
from .universe import to_decimal

_HL_INFO_URL = "https://api.hyperliquid.xyz/info"
_COINS_LLAMA_CHART_BASE = "https://coins.llama.fi/chart"

_CANDLE_CACHE: dict[tuple[str, str, int], tuple[int, dict[str, Any]]] = {}
_MARK_PRICE_CACHE: tuple[int, dict[str, Decimal]] | None = None
_CANDLE_TTL_SEC = 120
_MARK_TTL_SEC = 30


async def fetch_live_hl_mark_prices(*, use_cache: bool = True) -> dict[str, Decimal]:
    """Fetch all live Hyperliquid mid/mark prices in 1 keyless POST request (30s cache)."""
    global _MARK_PRICE_CACHE
    now_s = int(time.time())
    if use_cache and _MARK_PRICE_CACHE is not None and (now_s - _MARK_PRICE_CACHE[0]) < _MARK_TTL_SEC:
        return dict(_MARK_PRICE_CACHE[1])

    try:
        resp = await proxy_aware_post(
            _HL_INFO_URL,
            allow_hosts={"api.hyperliquid.xyz"},
            json_body={"type": "allMids"},
            timeout_s=8.0,
        )
        if resp.status_code == 200 and isinstance(resp.data, dict):
            out: dict[str, Decimal] = {}
            for k, v in resp.data.items():
                px = to_decimal(v)
                if px > Decimal("0"):
                    out[str(k).strip().upper()] = px
            if out:
                _MARK_PRICE_CACHE = (now_s, out)
                return dict(out)
    except Exception:
        pass
    return dict(_MARK_PRICE_CACHE[1]) if _MARK_PRICE_CACHE is not None else {}


def compute_chart_directional_move_decimal(
    *,
    latest_price_usd: Decimal,
    reference_price_usd: Decimal | None,
    direction: str | None = None,
) -> str | None:
    """Compute directional percentage move since reference price in exact Decimal."""
    if reference_price_usd is None or reference_price_usd <= Decimal("0") or latest_price_usd <= Decimal("0"):
        return None
    norm_dir = (direction or "").strip().upper()
    if "SHORT" in norm_dir:
        raw = ((reference_price_usd - latest_price_usd) / reference_price_usd) * Decimal("100")
    else:
        raw = ((latest_price_usd - reference_price_usd) / reference_price_usd) * Decimal("100")
    return str(raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def _summarize_candles(
    *,
    symbol: str,
    source: str,
    interval: str,
    candles: list[dict[str, Any]],
) -> dict[str, Any]:
    if not candles:
        return {
            "symbol": symbol,
            "source": source,
            "interval": interval,
            "candles": [],
            "latest_price": None,
            "change_period_pct": None,
            "high_period": None,
            "low_period": None,
        }
    highs = [to_decimal(c["h"]) for c in candles]
    lows = [to_decimal(c["l"]) for c in candles]
    first_c = to_decimal(candles[0]["o"])
    last_c = to_decimal(candles[-1]["c"])
    chg_pct: str | None = None
    if first_c > Decimal("0"):
        pct = (((last_c - first_c) / first_c) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        chg_pct = str(pct)
    return {
        "symbol": symbol,
        "source": source,
        "interval": interval,
        "candles": candles,
        "latest_price": str(last_c),
        "change_period_pct": chg_pct,
        "high_period": str(max(highs)),
        "low_period": str(min(lows)),
    }


async def fetch_asset_mini_chart(
    *,
    symbol: str,
    hours: int = 72,
    interval: str = "1h",
    defillama_coin_key: str | None = None,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Fetch 72h 1h OHLCV candles from Hyperliquid (or DefiLlama spot chart fallback)."""
    sym = symbol.strip().upper()
    clamped_hours = max(12, min(hours, 168))
    cache_key = (sym, interval, clamped_hours)
    now_s = int(time.time())
    if use_cache and cache_key in _CANDLE_CACHE:
        cached_ts, cached_val = _CANDLE_CACHE[cache_key]
        if (now_s - cached_ts) < _CANDLE_TTL_SEC:
            return cached_val

    end_ms = now_s * 1000
    start_ms = (now_s - clamped_hours * 3600) * 1000
    candles: list[dict[str, Any]] = []
    source = "hyperliquid"

    try:
        resp = await proxy_aware_post(
            _HL_INFO_URL,
            allow_hosts={"api.hyperliquid.xyz"},
            json_body={
                "type": "candleSnapshot",
                "req": {"coin": sym, "interval": interval, "startTime": start_ms, "endTime": end_ms},
            },
            timeout_s=8.0,
        )
        if resp.status_code == 200 and isinstance(resp.data, list):
            for row in resp.data:
                if not isinstance(row, dict):
                    continue
                o_px = to_decimal(row.get("o"))
                h_px = to_decimal(row.get("h"))
                l_px = to_decimal(row.get("l"))
                c_px = to_decimal(row.get("c"))
                v_val = to_decimal(row.get("v"))
                t_ms = int(to_decimal(row.get("t")))
                if c_px <= Decimal("0") or t_ms <= 0:
                    continue
                candles.append(
                    {
                        "t": t_ms,
                        "iso": datetime.fromtimestamp(t_ms // 1000, tz=timezone.utc).strftime("%m-%d %H:%M"),
                        "o": str(o_px),
                        "h": str(h_px),
                        "l": str(l_px),
                        "c": str(c_px),
                        "v": str(v_val),
                    }
                )
    except Exception:
        candles = []

    # Fallback to DefiLlama spot chart when asset isn't listed on Hyperliquid
    if not candles and defillama_coin_key:
        source = "defillama_spot"
        try:
            url = f"{_COINS_LLAMA_CHART_BASE}/{defillama_coin_key}?period=1h&span={clamped_hours}"
            resp2 = await proxy_aware_get(
                url,
                allow_hosts={"coins.llama.fi"},
                timeout_s=8.0,
            )
            if resp2.status_code == 200 and isinstance(resp2.data, dict):
                coins_map = resp2.data.get("coins") or {}
                coin_entry = coins_map.get(defillama_coin_key) or (next(iter(coins_map.values())) if coins_map else None)
                prices = (coin_entry or {}).get("prices") or []
                for idx, pt in enumerate(prices):
                    px = to_decimal(pt.get("price"))
                    ts_s = int(to_decimal(pt.get("timestamp")))
                    if px <= Decimal("0") or ts_s <= 0:
                        continue
                    prev_px = to_decimal(prices[idx - 1].get("price"), px) if idx > 0 else px
                    hi = max(prev_px, px)
                    lo = min(prev_px, px)
                    candles.append(
                        {
                            "t": ts_s * 1000,
                            "iso": datetime.fromtimestamp(ts_s, tz=timezone.utc).strftime("%m-%d %H:%M"),
                            "o": str(prev_px),
                            "h": str(hi),
                            "l": str(lo),
                            "c": str(px),
                            "v": "0",
                        }
                    )
        except Exception:
            candles = []

    result = _summarize_candles(symbol=sym, source=source, interval=interval, candles=candles)
    if candles:
        _CANDLE_CACHE[cache_key] = (now_s, result)
    return result
