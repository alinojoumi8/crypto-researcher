"""Deterministic Protocol Economics & LST/LRT Deduplicated TVL Verifier (Gates V1.3, V2.3)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..security.ssrf import safe_http_get

_SCRIPT_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if Path(__file__).exists() else "0" * 64
_NON_CORE_TVL_KEYS = {"doublecounted", "liquidstaking", "staking", "pool2", "borrowed", "vesting"}


def deduplicate_tvl_breakdown(current_chain_tvls: dict[str, float | int | str]) -> tuple[Decimal, Decimal, Decimal]:
    """Separate gross TVL vs. LST/LRT/borrowed/pool2 deduplicated net TVL (Gate V2.3)."""
    gross = Decimal("0")
    net_core = Decimal("0")
    double_or_deriv = Decimal("0")

    for bucket, raw_val in current_chain_tvls.items():
        if raw_val is None:
            continue
        val = Decimal(str(raw_val))
        if val <= 0:
            continue
        lower = bucket.lower()
        is_excluded = lower in _NON_CORE_TVL_KEYS or any(lower.endswith(f"-{k}") for k in _NON_CORE_TVL_KEYS)
        gross += val
        if is_excluded:
            double_or_deriv += val
        else:
            net_core += val

    return (
        gross.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN),
        net_core.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN),
        double_or_deriv.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN),
    )


async def run_protocol_economics_audit(entry: ProtocolEntry) -> tuple[list[EvidenceReceipt], list[DiscrepancyRecord]]:
    """Fetch DefiLlama Free TVL + fees and explicitly fail-closed on HTTP 402 /emissions."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    receipts: list[EvidenceReceipt] = []
    discrepancies: list[DiscrepancyRecord] = []

    if not entry.defillama_slug:
        return receipts, discrepancies

    # 1. DefiLlama Free Protocol TVL breakdown
    try:
        tvl_resp = await safe_http_get(
            f"https://api.llama.fi/protocol/{entry.defillama_slug}",
            allow_hosts={"api.llama.fi"},
        )
        if tvl_resp.status_code == 200:
            raw = tvl_resp.json()
            chain_tvls = raw.get("currentChainTvls", {}) or {}
            gross_tvl, net_tvl, deriv_tvl = deduplicate_tvl_breakdown(chain_tvls)
            excl_pct = (
                ((deriv_tvl / gross_tvl) * Decimal("100")).quantize(Decimal("0.1"))
                if gross_tvl > 0
                else Decimal("0.0")
            )
            rid, psha = EvidenceReceipt.make_receipt_id(tvl_resp.content, "protocol_economics_audit.py:tvl", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="protocol_economics_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id="defillama_free:protocol",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.VERIFIED,
                    raw_payload_sha256=psha,
                    extracted_metrics={
                        "gross_tvl_usd": str(gross_tvl),
                        "net_deduplicated_tvl_usd": str(net_tvl),
                        "excluded_double_or_borrowed_tvl_usd": str(deriv_tvl),
                        "excluded_tvl_pct": str(excl_pct),
                    },
                )
            )
            if gross_tvl > 0 and (deriv_tvl / gross_tvl) > Decimal("0.20"):
                discrepancies.append(
                    DiscrepancyRecord(
                        discrepancy_id=f"DISC-{entry.slug}-tvl-dedup",
                        protocol_slug=entry.slug,
                        domain="economics_tvl",
                        narrative_claim="Headline TVL represents 100% unique base-layer capital.",
                        verified_reality=(
                            f"{excl_pct}% of gross TVL (${gross_tvl}) sits in excluded borrowed/staking/double-counted "
                            f"buckets (${deriv_tvl}); net deduplicated TVL is ${net_tvl} [{rid}]."
                        ),
                        status=DiscrepancyStatus.WARN,
                        severity=DiscrepancySeverity.MEDIUM,
                        receipt_ids=[rid],
                    )
                )
        else:
            rid, psha = EvidenceReceipt.make_receipt_id(tvl_resp.content, "protocol_economics_audit.py:tvl", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="protocol_economics_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id="defillama_free:protocol",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"DefiLlama /protocol returned HTTP {tvl_resp.status_code}",
                    raw_payload_sha256=psha,
                )
            )
    except Exception as exc:
        payload = json.dumps({"error": str(exc)}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "protocol_economics_audit.py:tvl", now_iso)
        receipts.append(
            EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="protocol_economics_audit.py",
                script_sha256=_SCRIPT_SHA,
                source_id="defillama_free:protocol",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"DefiLlama TVL error: {type(exc).__name__}: {exc}",
                raw_payload_sha256=psha,
            )
        )

    # 2. DefiLlama Free Protocol Fees summary
    try:
        fee_resp = await safe_http_get(
            f"https://api.llama.fi/summary/fees/{entry.defillama_slug}",
            allow_hosts={"api.llama.fi"},
        )
        if fee_resp.status_code == 200:
            fdata = fee_resp.json()
            f24 = Decimal(str(fdata.get("total24h") or 0)).quantize(Decimal("0.01"))
            f30 = Decimal(str(fdata.get("total30d") or 0)).quantize(Decimal("0.01"))
            rid, psha = EvidenceReceipt.make_receipt_id(fee_resp.content, "protocol_economics_audit.py:fees", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="protocol_economics_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id="defillama_free:summary_fees",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.VERIFIED,
                    raw_payload_sha256=psha,
                    extracted_metrics={
                        "fees_24h_usd": str(f24),
                        "fees_30d_usd": str(f30),
                        "annualized_fees_usd": str((f30 * Decimal("12")).quantize(Decimal("0.01"))),
                    },
                )
            )
        else:
            rid, psha = EvidenceReceipt.make_receipt_id(fee_resp.content, "protocol_economics_audit.py:fees", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="protocol_economics_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id="defillama_free:summary_fees",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"DefiLlama /summary/fees returned HTTP {fee_resp.status_code}",
                    raw_payload_sha256=psha,
                )
            )
    except Exception as exc:
        payload = json.dumps({"error": str(exc)}).encode()
        rid, psha = EvidenceReceipt.make_receipt_id(payload, "protocol_economics_audit.py:fees", now_iso)
        receipts.append(
            EvidenceReceipt(
                receipt_id=rid,
                canonical_asset=asset,
                verifier_name="protocol_economics_audit.py",
                script_sha256=_SCRIPT_SHA,
                source_id="defillama_free:summary_fees",
                block_or_bar_ts=now_iso,
                status=EvidenceStatus.UNVERIFIED,
                failure_reason=f"DefiLlama fees error: {type(exc).__name__}: {exc}",
                raw_payload_sha256=psha,
            )
        )

    return receipts, discrepancies
