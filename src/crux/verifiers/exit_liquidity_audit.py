"""Deterministic Executable Exit Liquidity Ratio (ELR), DEX Quotes, Perp Funding/OI & Wash-Volume Verifier (V2.3, V2.4)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..proxy.clients.markets import (
    fetch_binance_depth,
    fetch_ccxt_fallback_orderbook,
    fetch_dex_sell_quotes,
    fetch_dexscreener_wash_metrics,
    fetch_hyperliquid_funding_and_oi,
    fetch_hyperliquid_l2_book,
)
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64


def simulate_orderbook_sell_impact_bps(
    bids: list[tuple[Decimal, Decimal]],
    *,
    mid_price: Decimal,
    sell_usd: Decimal,
) -> tuple[Decimal | None, Decimal]:
    """Simulate executing a market sell of `sell_usd` across L2 bid levels (exact Decimal math).

    Returns (slippage_bps_or_None_if_book_exhausted, filled_usd).
    """
    if mid_price <= 0 or sell_usd <= 0 or not bids:
        return None, Decimal("0")

    target_base = sell_usd / mid_price
    remaining_base = target_base
    proceeds_usd = Decimal("0")

    for price, qty in bids:
        if remaining_base <= 0:
            break
        take = min(remaining_base, qty)
        proceeds_usd += take * price
        remaining_base -= take

    if remaining_base > Decimal("0"):
        return None, proceeds_usd.quantize(Decimal("0.01"))

    avg_exec = proceeds_usd / target_base
    impact_bps = ((mid_price - avg_exec) / mid_price) * Decimal("10000")
    return max(Decimal("0"), impact_bps).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN), proceeds_usd.quantize(
        Decimal("0.01")
    )


def compute_plus_minus_2pct_depth(
    bids: list[tuple[Decimal, Decimal]],
    asks: list[tuple[Decimal, Decimal]],
    *,
    mid_price: Decimal,
) -> Decimal:
    lo = mid_price * Decimal("0.98")
    hi = mid_price * Decimal("1.02")
    bid_depth = sum((p * q for p, q in bids if p >= lo), Decimal("0"))
    ask_depth = sum((p * q for p, q in asks if p <= hi), Decimal("0"))
    return (bid_depth + ask_depth).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


async def run_exit_liquidity_audit(
    entry: ProtocolEntry,
    *,
    include_dex_quotes: bool = True,
) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Measure live CEX/HL L2 +-2% depth, $50K/$250K/$1M sell impact, DEX sell quotes, funding/OI, and wash-volume."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        bids: list[tuple[Decimal, Decimal]] = []
        asks: list[tuple[Decimal, Decimal]] = []
        source_id = ""
        raw_bytes = b"{}"

        if entry.hyperliquid_coin:
            bids, asks, raw_bytes = await fetch_hyperliquid_l2_book(entry.hyperliquid_coin)
            source_id = f"hyperliquid_l2Book:{entry.hyperliquid_coin}"
        else:
            sym_display = entry.cex_symbol or ""
            bids, asks, raw_bytes, code = await fetch_binance_depth(sym_display)
            if code == 200 and bids and asks:
                source_id = f"binance_depth:{sym_display.replace('/', '')}"
            else:
                fb = await fetch_ccxt_fallback_orderbook(sym_display)
                if fb is not None:
                    source_id, bids, asks, raw_bytes = fb
                else:
                    rid, psha = EvidenceReceipt.make_receipt_id(raw_bytes or b"{}", "exit_liquidity_audit.py", now_iso)
                    return (
                        EvidenceReceipt(
                            receipt_id=rid,
                            canonical_asset=asset,
                            verifier_name="exit_liquidity_audit.py",
                            script_sha256=_SCRIPT_SHA,
                            source_id=f"binance_depth:{sym_display.replace('/', '')}",
                            block_or_bar_ts=now_iso,
                            status=EvidenceStatus.UNVERIFIED,
                            failure_reason=f"Binance depth returned HTTP {code} for {sym_display} (no ccxt fallback match)",
                            raw_payload_sha256=psha,
                        ),
                        [],
                    )

        mid = (bids[0][0] + asks[0][0]) / Decimal("2")
        depth_2pct = compute_plus_minus_2pct_depth(bids, asks, mid_price=mid)
        imp_50k, _ = simulate_orderbook_sell_impact_bps(bids, mid_price=mid, sell_usd=Decimal("50000"))
        imp_250k, _ = simulate_orderbook_sell_impact_bps(bids, mid_price=mid, sell_usd=Decimal("250000"))
        imp_1m, _ = simulate_orderbook_sell_impact_bps(bids, mid_price=mid, sell_usd=Decimal("1000000"))

        elr_250k = (
            (Decimal("1") - (imp_250k / Decimal("10000"))).quantize(Decimal("0.0001"))
            if imp_250k is not None
            else Decimal("0.0000")
        )

        metrics: dict[str, str] = {
            "mid_price_usd": str(mid.quantize(Decimal("0.0001"))),
            "cex_depth_plus_minus_2pct_usd": str(depth_2pct),
            "elr_probe_size_usd": "250000",
            "sell_impact_50k_bps": str(imp_50k) if imp_50k is not None else "BOOK_EXHAUSTED",
            "sell_impact_250k_bps": str(imp_250k) if imp_250k is not None else "BOOK_EXHAUSTED",
            "sell_impact_1m_bps": str(imp_1m) if imp_1m is not None else "BOOK_EXHAUSTED",
            "executable_liquidity_ratio_250k": str(elr_250k),
        }

        # Live Hyperliquid perpetual funding rate & open interest (if available for this coin)
        hl_coin = entry.hyperliquid_coin or ((entry.cex_symbol or "").split("/")[0] if entry.cex_symbol else None)
        if hl_coin:
            hl_perp = await fetch_hyperliquid_funding_and_oi(hl_coin)
            if hl_perp:
                metrics.update(hl_perp)

        # Live DEX sell quotes (Jupiter / KyberSwap) + DexScreener wash-volume & FDV ratio
        if include_dex_quotes:
            if entry.expected_decimals is not None:
                dex_quotes = await fetch_dex_sell_quotes(
                    chain_id=entry.chain_id,
                    token_address=entry.token_address,
                    decimals=entry.expected_decimals,
                    mid_price_usd=mid,
                )
                metrics.update(dex_quotes)

            ds_metrics = await fetch_dexscreener_wash_metrics(entry.token_address, chain_id=entry.chain_id)
            metrics.update(ds_metrics)
            if ds_metrics.get("fdv_usd") and depth_2pct > 0:
                fdv_ratio = (Decimal(ds_metrics["fdv_usd"]) / depth_2pct).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
                metrics["fdv_to_depth_2pct_ratio"] = str(fdv_ratio)

        # Hash canonical bundle covering orderbook + all attached perp/DEX/wash metrics (Gate V1.1)
        combined_payload = json.dumps(
            {
                "source_id": source_id,
                "orderbook_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                "extracted_metrics": metrics,
            },
            sort_keys=True,
        ).encode("utf-8")
        rid, psha = EvidenceReceipt.make_receipt_id(combined_payload, "exit_liquidity_audit.py", now_iso)
        receipt = EvidenceReceipt(
            receipt_id=rid,
            canonical_asset=asset,
            verifier_name="exit_liquidity_audit.py",
            script_sha256=_SCRIPT_SHA,
            source_id=source_id,
            block_or_bar_ts=now_iso,
            status=EvidenceStatus.VERIFIED,
            raw_payload_sha256=psha,
            extracted_metrics=metrics,
        )

        discrepancies: list[DiscrepancyRecord] = []
        if imp_250k is None or imp_250k > Decimal("300"):
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-thin-liquidity",
                    protocol_slug=entry.slug,
                    domain="exit_liquidity",
                    narrative_claim="Token exhibits deep executable market liquidity.",
                    verified_reality=(
                        f"Thin exit liquidity on {source_id}: $250K sell impact is "
                        f"{metrics['sell_impact_250k_bps']} bps (ELR={elr_250k}, +-2% depth=${depth_2pct}) [{rid}]."
                    ),
                    status=DiscrepancyStatus.CONTRADICTION,
                    severity=DiscrepancySeverity.HIGH,
                    receipt_ids=[rid],
                )
            )

        # Flag paper-FDV vs. realizable exit-liquidity mirage (Gate V2.3)
        if "fdv_to_depth_2pct_ratio" in metrics and Decimal(metrics["fdv_to_depth_2pct_ratio"]) > Decimal("500"):
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-fdv-depth-mirage",
                    protocol_slug=entry.slug,
                    domain="exit_liquidity",
                    narrative_claim="Fully diluted valuation is supported by proportionate executable exit depth.",
                    verified_reality=(
                        f"FDV_DEPTH_MIRAGE: Paper FDV (${metrics['fdv_usd']}) is {metrics['fdv_to_depth_2pct_ratio']}x "
                        f"executable +-2% CEX depth (${depth_2pct}) [{rid}]."
                    ),
                    status=DiscrepancyStatus.WARN,
                    severity=DiscrepancySeverity.MEDIUM,
                    receipt_ids=[rid],
                )
            )

        # Flag DEX wash-trading signature (Gate V2.4: extreme 24h volume-to-liquidity ratio on thin pools)
        if (
            "dex_vol_to_liquidity_ratio" in metrics
            and "dex_top_pool_liquidity_usd" in metrics
            and Decimal(metrics["dex_vol_to_liquidity_ratio"]) > Decimal("25.0")
            and Decimal(metrics["dex_top_pool_liquidity_usd"]) < Decimal("5000000")
        ):
            discrepancies.append(
                DiscrepancyRecord(
                    discrepancy_id=f"DISC-{entry.slug}-dex-wash-volume",
                    protocol_slug=entry.slug,
                    domain="exit_liquidity",
                    narrative_claim="Reported DEX 24h trading volume reflects organic liquidity depth.",
                    verified_reality=(
                        f"WASH_VOLUME_ANOMALY: DEX 24h volume (${metrics['dex_top_pool_vol_24h_usd']}) is "
                        f"{metrics['dex_vol_to_liquidity_ratio']}x top-pool liquidity "
                        f"(${metrics['dex_top_pool_liquidity_usd']}) [{rid}]."
                    ),
                    status=DiscrepancyStatus.WARN,
                    severity=DiscrepancySeverity.HIGH,
                    receipt_ids=[rid],
                )
            )

        return receipt, discrepancies

    except Exception as exc:
        payload = json.dumps({"error": str(exc)}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "exit_liquidity_audit.py", now_iso)
        return (
            EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="exit_liquidity_audit.py",
                script_sha256=_SCRIPT_SHA,
                source_id="exit_liquidity_error",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"Exit liquidity probe failed: {type(exc).__name__}: {exc}",
                raw_payload_sha256=psha,
            ),
            [],
        )
