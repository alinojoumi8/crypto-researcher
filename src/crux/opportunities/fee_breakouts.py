"""$0 DefiLlama 7d-vs-30d Fee Acceleration Breakout Scanner (7-30d Horizon).

Scans all ~3,450 protocols from `api.llama.fi/overview/fees` in one bulk call, filtering to liquid
fee generators (`fees_7d >= $250K`, non-zero prior week baseline to reject brand-new listing spikes),
and flags protocols whose 7-day fee run-rate is accelerating >= 1.75x (max score at >= 2.0x) vs 30-day average.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any

from ..schemas.opportunity import (
    HorizonBucket,
    InvalidationRule,
    LinkageStatus,
    OpportunitySignal,
    SetupDirection,
    SignalEngine,
)
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from .universe import (
    DEFAULT_MIN_FEES_7D_USD,
    DefiLlamaFeeProtocol,
    HyperliquidPerpMarket,
    RegistryBridge,
    build_venue_links,
    fetch_defillama_fee_universe,
    make_canonical_asset_for_signal,
)

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64

# Exclude pure stablecoin issuers / L1 base-fee chains with no directional protocol-token fee breakout trade
_EXCLUDED_CATEGORIES = frozenset({"Stablecoin Issuer", "Chain", "CEX"})
_EXCLUDED_SLUGS = frozenset({"tether", "circle", "usdt", "usdc", "bitcoin", "ethereum", "solana", "tron"})


def evaluate_fee_breakout_signals(
    *,
    liquid_protocols: list[DefiLlamaFeeProtocol],
    bridge: RegistryBridge,
    hl_markets_by_coin: dict[str, HyperliquidPerpMarket] | None = None,
    min_accel_ratio: Decimal = Decimal("1.75"),
    min_7d_fees_usd: Decimal = DEFAULT_MIN_FEES_7D_USD,
    now: datetime | None = None,
) -> list[OpportunitySignal]:
    """Deterministically detect 7d-vs-30d fee inflections using 100% Decimal arithmetic."""
    ref_now = now or datetime.now(timezone.utc)
    now_iso = ref_now.strftime("%Y-%m-%dT%H:%M:%SZ")
    hl_map = hl_markets_by_coin or {}
    signals: list[OpportunitySignal] = []

    for proto in liquid_protocols:
        if proto.canonical_slug in _EXCLUDED_SLUGS or proto.category in _EXCLUDED_CATEGORIES:
            continue
        if proto.fees_7d_usd < min_7d_fees_usd or proto.fees_30d_usd <= Decimal("0"):
            continue
        # Require non-trivial prior-week baseline (>= $25K) so newly indexed 1-day listings cannot fake a 10x spike
        if proto.fees_prior_7d_usd < Decimal("25000"):
            continue

        daily_7d = proto.fees_7d_usd / Decimal("7")
        daily_30d = proto.fees_30d_usd / Decimal("30")
        if daily_30d <= Decimal("0"):
            continue
        accel_7d_vs_30d = (daily_7d / daily_30d).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        wow_ratio = (proto.fees_7d_usd / proto.fees_prior_7d_usd).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

        if accel_7d_vs_30d < min_accel_ratio or wow_ratio < Decimal("1.25"):
            continue

        entry, linkage = bridge.match_defillama_protocol(proto)
        hl_coin: str | None = None
        if entry is not None and entry.hyperliquid_coin:
            hl_coin = entry.hyperliquid_coin.strip().upper()
        elif entry is not None and entry.cex_symbol and "/" in entry.cex_symbol:
            cand_coin = entry.cex_symbol.split("/", 1)[0].strip().upper()
            if cand_coin in hl_map:
                hl_coin = cand_coin

        hl_mkt = hl_map.get(hl_coin) if hl_coin else None
        ref_price = hl_mkt.mark_price_usd if hl_mkt is not None else None
        day_vol = hl_mkt.day_volume_usd if hl_mkt is not None else None
        chg_24h = hl_mkt.change_24h_pct if hl_mkt is not None else None

        # Score raw strength: 2.0x+ acceleration & multi-million 7d fees score highest; penalize already-parabolic +25% 24h runs
        base_pts = min(Decimal("68"), (accel_7d_vs_30d - Decimal("1.0")) * Decimal("46"))
        scale_bonus = (
            Decimal("20")
            if proto.fees_7d_usd >= Decimal("5000000")
            else (Decimal("14") if proto.fees_7d_usd >= Decimal("1000000") else Decimal("8"))
        )
        lag_bonus = Decimal("10") if (chg_24h is not None and chg_24h <= Decimal("5.0")) else Decimal("0")
        chase_penalty = Decimal("15") if (chg_24h is not None and chg_24h >= Decimal("20.0")) else Decimal("0")
        raw_strength = max(Decimal("0"), min(Decimal("100"), base_pts + scale_bonus + lag_bonus - chase_penalty)).quantize(
            Decimal("0.1"),
            rounding=ROUND_HALF_EVEN,
        )

        # Tradable perp or verified registry token -> LONG SETUP; unlinked protocol without perp -> CATALYST WATCH
        direction = (
            SetupDirection.LONG
            if (linkage == LinkageStatus.REGISTRY_VERIFIED or hl_mkt is not None)
            else SetupDirection.WATCH
        )
        asset_symbol = hl_coin or (
            entry.cex_symbol.split("/", 1)[0].strip().upper()
            if (entry is not None and entry.cex_symbol and "/" in entry.cex_symbol)
            else proto.canonical_slug.upper()[:16]
        )
        asset = make_canonical_asset_for_signal(
            entry=entry,
            fallback_slug=proto.canonical_slug,
            chain_id="defillama:fees",
        )
        annualized_7d = (daily_7d * Decimal("365")).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

        metrics: dict[str, str] = {
            "defillama_slug": proto.canonical_slug,
            "fees_7d_usd": str(proto.fees_7d_usd),
            "fees_prior_7d_usd": str(proto.fees_prior_7d_usd),
            "fees_30d_usd": str(proto.fees_30d_usd),
            "fee_accel_7d_vs_30d_x": str(accel_7d_vs_30d),
            "fee_wow_ratio_x": str(wow_ratio),
            "fees_7d_annualized_usd": str(annualized_7d),
            "category": proto.category,
        }
        if ref_price is not None:
            metrics["reference_price_usd"] = str(ref_price)
        if chg_24h is not None:
            metrics["change_24h_pct"] = str(chg_24h)
        if day_vol is not None:
            metrics["hl_day_volume_usd"] = str(day_vol)

        payload_bytes = json.dumps({"slug": proto.canonical_slug, "metrics": metrics}, sort_keys=True).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(payload_bytes, "fee_breakouts.py", now_iso)
        rcpt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="fee_breakouts.py",
            script_sha256=_SCRIPT_SHA,
            source_id=f"defillama_fee_breakout:{proto.canonical_slug}",
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.VERIFIED,
            freshness_ttl_sec=3600,
            raw_payload_sha256=psha,
            extracted_metrics=metrics,
        )

        price_note = f" while 24h price is {chg_24h}%" if chg_24h is not None else ""
        summary = (
            f"7d fees hit ${proto.fees_7d_usd:,.0f} ({accel_7d_vs_30d}x vs 30d pace; {wow_ratio}x WoW; "
            f"${annualized_7d:,.0f} annualized){price_note} [{rid}]."
        )
        invalidation = InvalidationRule(
            condition=f"Invalidated if 7d fee run-rate drops below 1.2x 30d pace (< ${(daily_30d * Decimal('8.4')):,.0f}/wk)",
            metric="fee_accel_7d_vs_30d_x",
            threshold_value="< 1.20x",
            horizon_days=14,
        )

        links = build_venue_links(hl_coin=hl_coin, entry=entry)
        links.setdefault("defillama", f"https://defillama.com/protocol/{proto.canonical_slug}")
        sig_id = f"SIG-FEE-{hashlib.sha256(f'{proto.canonical_slug}:{rid}'.encode()).hexdigest()[:10]}"

        signals.append(
            OpportunitySignal(
                signal_id=sig_id,
                engine=SignalEngine.FEE_BREAKOUTS,
                asset_symbol=asset_symbol,
                protocol_slug=entry.slug if entry is not None else None,
                display_name=entry.name if entry is not None else proto.name,
                linkage_status=linkage,
                direction=direction,
                horizon=HorizonBucket.SWING_14D,
                raw_strength=raw_strength,
                reference_price_usd=ref_price,
                day_volume_usd=day_vol,
                depth_2pct_usd=None,
                summary=summary,
                metrics=metrics,
                receipt=rcpt,
                invalidation=invalidation,
                venue_links=links,
                observed_at_utc=ref_now,
            )
        )

    signals.sort(key=lambda s: s.raw_strength, reverse=True)
    return signals


async def scan_fee_breakouts(
    *,
    bridge: RegistryBridge,
    hl_markets_by_coin: dict[str, HyperliquidPerpMarket] | None = None,
    liquid_protocols: list[DefiLlamaFeeProtocol] | None = None,
    min_7d_fees_usd: Decimal = DEFAULT_MIN_FEES_7D_USD,
    min_accel_ratio: Decimal = Decimal("1.75"),
) -> tuple[list[OpportunitySignal], dict[str, Any]]:
    """Run live $0 DefiLlama bulk fee-acceleration scan."""
    total_scanned = 0
    if liquid_protocols is None:
        all_p, liquid_protocols, _ = await fetch_defillama_fee_universe(min_7d_fees_usd=min_7d_fees_usd)
        total_scanned = len(all_p)
    else:
        total_scanned = len(liquid_protocols)

    signals = evaluate_fee_breakout_signals(
        liquid_protocols=liquid_protocols,
        bridge=bridge,
        hl_markets_by_coin=hl_markets_by_coin,
        min_accel_ratio=min_accel_ratio,
        min_7d_fees_usd=min_7d_fees_usd,
    )
    return signals, {
        "protocols_scanned": total_scanned,
        "liquid_fee_protocols": len(liquid_protocols),
        "breakout_signals": len(signals),
    }
