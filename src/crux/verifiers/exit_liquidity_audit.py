"""Deterministic Executable Exit Liquidity Ratio (ELR) Verifier (Gates V2.3, V2.4)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get, safe_http_post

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
    return max(Decimal("0"), impact_bps).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN), proceeds_usd.quantize(Decimal("0.01"))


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


async def run_exit_liquidity_audit(entry: ProtocolEntry) -> tuple[EvidenceReceipt, list[DiscrepancyRecord]]:
    """Measure live L2 orderbook +-2% depth and $50K / $250K / $1M sell impact on Binance or Hyperliquid."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        if entry.hyperliquid_coin:
            resp = await safe_http_post(
                "https://api.hyperliquid.xyz/info",
                allow_hosts={"api.hyperliquid.xyz"},
                json_body={"type": "l2Book", "coin": entry.hyperliquid_coin},
            )
            resp.raise_for_status()
            book = resp.json()
            levels = book.get("levels", [[], []])
            bids = [(Decimal(lvl["px"]), Decimal(lvl["sz"])) for lvl in levels[0]]
            asks = [(Decimal(lvl["px"]), Decimal(lvl["sz"])) for lvl in levels[1]]
            source_id = f"hyperliquid_l2Book:{entry.hyperliquid_coin}"
            raw_bytes = resp.content
        else:
            sym = (entry.cex_symbol or "").replace("/", "")
            resp = await safe_http_get(
                f"https://api.binance.com/api/v3/depth?symbol={sym}&limit=500",
                allow_hosts={"api.binance.com"},
            )
            if resp.status_code != 200:
                rid, psha = EvidenceReceipt.make_receipt_id(resp.content, "exit_liquidity_audit.py", now_iso)
                return (
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="exit_liquidity_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id=f"binance_depth:{sym}",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.UNVERIFIED,
                        failure_reason=f"Binance depth returned HTTP {resp.status_code} for {sym}",
                        raw_payload_sha256=psha,
                    ),
                    [],
                )
            book = resp.json()
            bids = [(Decimal(p), Decimal(q)) for p, q in book.get("bids", [])]
            asks = [(Decimal(p), Decimal(q)) for p, q in book.get("asks", [])]
            source_id = f"binance_depth:{sym}"
            raw_bytes = resp.content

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

        rid, psha = EvidenceReceipt.make_receipt_id(raw_bytes, "exit_liquidity_audit.py", now_iso)
        metrics = {
            "mid_price_usd": str(mid.quantize(Decimal("0.0001"))),
            "cex_depth_plus_minus_2pct_usd": str(depth_2pct),
            "elr_probe_size_usd": "250000",
            "sell_impact_50k_bps": str(imp_50k) if imp_50k is not None else "BOOK_EXHAUSTED",
            "sell_impact_250k_bps": str(imp_250k) if imp_250k is not None else "BOOK_EXHAUSTED",
            "sell_impact_1m_bps": str(imp_1m) if imp_1m is not None else "BOOK_EXHAUSTED",
            "executable_liquidity_ratio_250k": str(elr_250k),
        }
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
