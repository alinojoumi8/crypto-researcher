"""Live Real-Money Probability Baselines: Polymarket, Kalshi, and Deribit Options IV (CRUX-19, Gates V4.3, V5.2)."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..schemas.identity import CanonicalAsset
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


@dataclass(frozen=True)
class MarketBaselineAnchor:
    venue: str
    market_id: str
    question: str
    p_baseline: Decimal
    liquidity_or_oi_usd: Decimal
    receipt: EvidenceReceipt


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black_scholes_prob_above_strike(
    *,
    spot: float,
    strike: float,
    iv_annual: float,
    days_to_expiry: float,
    risk_free_rate: float = 0.04,
) -> Decimal:
    """Compute risk-neutral implied probability P(S_T >= K) = N(d2) clamped to [0.01, 0.99]."""
    if spot <= 0 or strike <= 0 or iv_annual <= 0 or days_to_expiry <= 0:
        raise ValueError("spot, strike, iv_annual, and days_to_expiry must all be > 0")
    t = days_to_expiry / 365.0
    d2 = (math.log(spot / strike) + (risk_free_rate - 0.5 * iv_annual * iv_annual) * t) / (iv_annual * math.sqrt(t))
    prob = max(0.01, min(0.99, _norm_cdf(d2)))
    return Decimal(str(prob)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)


def _baseline_asset(slug: str, symbol: str) -> CanonicalAsset:
    return CanonicalAsset(protocol_slug=slug, chain_id="market:baseline", token_address=f"native:{symbol}")


async def fetch_polymarket_baseline(
    *,
    query: str = "bitcoin",
    protocol_slug: str = "hyperliquid",
    limit: int = 10,
) -> MarketBaselineAnchor | None:
    """Fetch keyless live Polymarket Gamma implied probability for the top active matching market."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    resp = await safe_http_get(
        "https://gamma-api.polymarket.com/markets",
        allow_hosts={"gamma-api.polymarket.com"},
        params={"active": "true", "closed": "false", "limit": str(limit), "order": "volume24hr", "ascending": "false"},
    )
    if resp.status_code != 200:
        return None
    markets = resp.json()
    if not isinstance(markets, list) or not markets:
        return None

    q_lower = query.lower()
    chosen = next((m for m in markets if q_lower in str(m.get("question", "")).lower()), markets[0])
    prices_raw = chosen.get("outcomePrices")
    if isinstance(prices_raw, str):
        prices = json.loads(prices_raw)
    else:
        prices = prices_raw or ["0.50"]
    raw_p = Decimal(str(prices[0])) if prices else Decimal("0.50")
    p_clamped = max(Decimal("0.01"), min(Decimal("0.99"), raw_p)).quantize(Decimal("0.0001"))
    liq = Decimal(str(chosen.get("liquidityNum") or chosen.get("volume24hr") or 0)).quantize(Decimal("0.01"))

    rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "baselines.py:polymarket", now_iso)
    rcpt = EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=_baseline_asset(protocol_slug, "POLY"),
        verifier_name="baselines.py",
        script_sha256=_SCRIPT_SHA,
        source_id="polymarket_gamma:markets",
        block_or_bar_ts=now_iso,
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256=psha,
        extracted_metrics={
            "p_baseline": str(p_clamped),
            "market_liquidity_usd": str(liq),
        },
        metadata={"market_id": str(chosen.get("id", "")), "question": str(chosen.get("question", ""))},
    )
    return MarketBaselineAnchor(
        venue="polymarket",
        market_id=str(chosen.get("id", "")),
        question=str(chosen.get("question", "")),
        p_baseline=p_clamped,
        liquidity_or_oi_usd=liq,
        receipt=rcpt,
    )


async def fetch_kalshi_baseline(
    *,
    series_ticker: str | None = None,
    protocol_slug: str = "hyperliquid",
) -> MarketBaselineAnchor | None:
    """Fetch keyless public Kalshi v2 market mid-price implied probability."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    params = {"status": "open", "limit": "20"}
    if series_ticker:
        params["series_ticker"] = series_ticker
    resp = await safe_http_get(
        "https://api.elections.kalshi.com/trade-api/v2/markets",
        allow_hosts={"api.elections.kalshi.com"},
        params=params,
    )
    if resp.status_code != 200:
        return None
    markets = resp.json().get("markets", []) or []
    if not markets:
        return None

    # Prefer a market with live non-zero liquidity/yes_bid or last_price
    chosen = next(
        (m for m in markets if (m.get("yes_bid") or 0) > 0 or (m.get("last_price") or 0) > 0),
        markets[0],
    )
    yb = chosen.get("yes_bid") or 0
    ya = chosen.get("yes_ask") or 0
    lp = chosen.get("last_price") or 50
    cents = (yb + ya) / 2.0 if (yb > 0 and ya > 0) else float(lp)
    raw_p = Decimal(str(cents / 100.0))
    p_clamped = max(Decimal("0.01"), min(Decimal("0.99"), raw_p)).quantize(Decimal("0.0001"))
    oi = Decimal(str(chosen.get("open_interest") or 0)).quantize(Decimal("0.01"))

    rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "baselines.py:kalshi", now_iso)
    rcpt = EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=_baseline_asset(protocol_slug, "KALSHI"),
        verifier_name="baselines.py",
        script_sha256=_SCRIPT_SHA,
        source_id="kalshi_public_v2:markets",
        block_or_bar_ts=now_iso,
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256=psha,
        extracted_metrics={"p_baseline": str(p_clamped), "open_interest_contracts": str(oi)},
        metadata={"ticker": str(chosen.get("ticker", "")), "title": str(chosen.get("title", ""))},
    )
    return MarketBaselineAnchor(
        venue="kalshi",
        market_id=str(chosen.get("ticker", "")),
        question=str(chosen.get("title", "")),
        p_baseline=p_clamped,
        liquidity_or_oi_usd=oi,
        receipt=rcpt,
    )


async def fetch_deribit_implied_prob(
    *,
    currency: str = "BTC",
    target_multiplier: float = 1.10,
    horizon_days: int = 30,
) -> MarketBaselineAnchor | None:
    """Compute live Deribit options-implied probability P(S_T >= spot * target_multiplier) via public API."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    idx_name = f"{currency.lower()}_usd"
    idx_resp = await safe_http_get(
        "https://www.deribit.com/api/v2/public/get_index_price",
        allow_hosts={"www.deribit.com"},
        params={"index_name": idx_name},
    )
    if idx_resp.status_code != 200:
        return None
    spot = float(idx_resp.json().get("result", {}).get("index_price") or 0)
    if spot <= 0:
        return None

    # Pull live Deribit option book summary to estimate median ATM mark_iv
    book_resp = await safe_http_get(
        "https://www.deribit.com/api/v2/public/get_book_summary_by_currency",
        allow_hosts={"www.deribit.com"},
        params={"currency": currency.upper(), "kind": "option"},
    )
    if book_resp.status_code != 200:
        return None
    summaries = book_resp.json().get("result", []) or []
    ivs = sorted(
        float(s["mark_iv"]) / 100.0
        for s in summaries
        if s.get("mark_iv") and 5.0 <= float(s["mark_iv"]) <= 250.0 and float(s.get("open_interest") or 0) > 0
    )
    if not ivs:
        return None
    median_iv = ivs[len(ivs) // 2]
    strike = round(spot * target_multiplier, 2)
    p_imp = black_scholes_prob_above_strike(
        spot=spot,
        strike=strike,
        iv_annual=median_iv,
        days_to_expiry=float(horizon_days),
    )
    total_oi = Decimal(str(sum(float(s.get("open_interest") or 0) for s in summaries) * spot)).quantize(Decimal("0.01"))

    payload = json.dumps({"currency": currency, "spot": spot, "strike": strike, "median_iv": median_iv, "p": str(p_imp)}, sort_keys=True).encode()
    rid, psha = EvidenceReceipt.make_receipt_id(payload, "baselines.py:deribit", now_iso)
    rcpt = EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=_baseline_asset(currency.lower(), currency.upper()),
        verifier_name="baselines.py",
        script_sha256=_SCRIPT_SHA,
        source_id=f"deribit_public:{currency.upper()}_options",
        block_or_bar_ts=now_iso,
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256=psha,
        extracted_metrics={
            "spot_usd": str(Decimal(str(spot)).quantize(Decimal("0.01"))),
            "target_strike_usd": str(Decimal(str(strike)).quantize(Decimal("0.01"))),
            "median_mark_iv_pct": str(Decimal(str(median_iv * 100)).quantize(Decimal("0.1"))),
            "p_baseline": str(p_imp),
            "options_total_oi_usd": str(total_oi),
        },
    )
    return MarketBaselineAnchor(
        venue="deribit",
        market_id=f"{currency.upper()}-{horizon_days}D-{strike}",
        question=f"Will {currency.upper()} trade >= ${strike:.2f} in {horizon_days} days (Deribit IV={median_iv*100:.1f}%)?",
        p_baseline=p_imp,
        liquidity_or_oi_usd=total_oi,
        receipt=rcpt,
    )
