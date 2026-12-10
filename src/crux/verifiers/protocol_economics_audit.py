"""Deterministic Protocol Economics, Revenue Accrual, FDV & LST/LRT Deduplicated TVL Verifier (Gates V1.3, V2.3)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..proxy.clients.evm_rpc import (
    TOTAL_SUPPLY_SELECTOR,
    decode_abi_uint256,
    evm_rpc_call,
    pick_working_evm_rpc,
    rpc_candidates_for,
)
from ..proxy.clients.fundamentals import (
    fetch_defillama_coin_price,
    fetch_defillama_fees_summary,
    fetch_defillama_protocol_tvl,
    fetch_defillama_protocol_yields_summary,
    probe_defillama_emissions,
)
from ..proxy.clients.solana_rpc import solana_get_token_supply
from ..proxy.clients.transport import is_sandbox_mode
from ..registry import ProtocolEntry
from ..schemas.discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from .decimals import scale_token_amount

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


async def _fetch_onchain_fdv_metrics(entry: ProtocolEntry) -> dict[str, str]:
    """Compute exact Decimal price & FDV via coins.llama.fi + live on-chain totalSupply() / getTokenSupply()."""
    coin_info = await fetch_defillama_coin_price(entry.chain_id, entry.token_address)
    if not coin_info or coin_info.get("price") is None:
        return {}
    price = Decimal(str(coin_info["price"]))
    if price <= 0:
        return {}
    dec = coin_info.get("decimals")
    if dec is None:
        dec = entry.expected_decimals
    out: dict[str, str] = {"token_price_usd": str(price.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN))}

    try:
        if entry.chain_id.startswith("eip155:") and entry.token_address.startswith("0x") and dec is not None:
            candidates, numeric_chain, _ = rpc_candidates_for(entry.chain_id)
            rpc_url, _, blk_resp = await pick_working_evm_rpc(
                entry.chain_id,
                candidates=candidates,
                expected_chain_id=numeric_chain,
            )
            direct_url = None if is_sandbox_mode() else rpc_url
            blk_hex = blk_resp["result"]["number"]
            ts_resp = await evm_rpc_call(
                chain_id=entry.chain_id,
                rpc_url=direct_url,
                method="eth_call",
                params=[{"to": entry.token_address, "data": TOTAL_SUPPLY_SELECTOR}, blk_hex],
            )
            raw_supply = decode_abi_uint256(ts_resp.get("result"))
            if raw_supply and raw_supply > 0:
                norm_supply = scale_token_amount(raw_supply, int(dec))
                fdv = (norm_supply * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
                out["total_supply_normalized"] = str(norm_supply.quantize(Decimal("0.01")))
                out["fdv_usd"] = str(fdv)
        elif entry.chain_id.startswith("solana:"):
            sup = await solana_get_token_supply(entry.token_address)
            if sup is not None:
                raw_supply, s_dec = sup
                norm_supply = scale_token_amount(raw_supply, s_dec)
                fdv = (norm_supply * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
                out["total_supply_normalized"] = str(norm_supply.quantize(Decimal("0.01")))
                out["fdv_usd"] = str(fdv)
    except Exception:
        pass
    return out


async def run_protocol_economics_audit(
    entry: ProtocolEntry,
    *,
    include_yields: bool = False,
    include_emissions_probe: bool = False,
) -> tuple[list[EvidenceReceipt], list[DiscrepancyRecord]]:
    """Fetch DefiLlama Free TVL, fees + revenue accrual, live on-chain FDV, and optional yields/402 emissions."""
    asset = entry.to_canonical_asset()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    receipts: list[EvidenceReceipt] = []
    discrepancies: list[DiscrepancyRecord] = []

    if not entry.defillama_slug:
        return receipts, discrepancies

    # 1. DefiLlama Free Protocol TVL breakdown + live on-chain FDV
    try:
        tvl_resp = await fetch_defillama_protocol_tvl(entry.defillama_slug)
        if tvl_resp.status_code == 200 and isinstance(tvl_resp.data, dict):
            raw = tvl_resp.data
            chain_tvls = raw.get("currentChainTvls", {}) or {}
            gross_tvl, net_tvl, deriv_tvl = deduplicate_tvl_breakdown(chain_tvls)
            excl_pct = (
                ((deriv_tvl / gross_tvl) * Decimal("100")).quantize(Decimal("0.1"))
                if gross_tvl > 0
                else Decimal("0.0")
            )
            fdv_metrics = await _fetch_onchain_fdv_metrics(entry)
            metrics: dict[str, str] = {
                "gross_tvl_usd": str(gross_tvl),
                "net_deduplicated_tvl_usd": str(net_tvl),
                "excluded_double_or_borrowed_tvl_usd": str(deriv_tvl),
                "excluded_tvl_pct": str(excl_pct),
            }
            metrics.update(fdv_metrics)
            if include_yields:
                y_summary = await fetch_defillama_protocol_yields_summary(entry.defillama_slug)
                if y_summary:
                    metrics.update(y_summary)

            combined_tvl_payload = json.dumps(
                {
                    "tvl_sha256": hashlib.sha256(tvl_resp.content).hexdigest(),
                    "extracted_metrics": metrics,
                },
                sort_keys=True,
            ).encode("utf-8")
            rid, psha = EvidenceReceipt.make_receipt_id(
                combined_tvl_payload, "protocol_economics_audit.py:tvl", now_iso
            )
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
                    replay_command=f"curl -s https://api.llama.fi/protocol/{entry.defillama_slug}",
                    extracted_metrics=metrics,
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
            rid, psha = EvidenceReceipt.make_receipt_id(
                tvl_resp.content or b"{}", "protocol_economics_audit.py:tvl", now_iso
            )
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

    # 2. DefiLlama Free Protocol Fees AND Protocol Revenue (separating gross fees vs. protocol accrual — Gate V2.3)
    try:
        fee_resp = await fetch_defillama_fees_summary(entry.defillama_slug, data_type="dailyFees")
        if fee_resp.status_code == 200 and isinstance(fee_resp.data, dict):
            fdata = fee_resp.data
            f24 = Decimal(str(fdata.get("total24h") or 0)).quantize(Decimal("0.01"))
            f30 = Decimal(str(fdata.get("total30d") or 0)).quantize(Decimal("0.01"))
            fee_metrics: dict[str, str] = {
                "fees_24h_usd": str(f24),
                "fees_30d_usd": str(f30),
                "annualized_fees_usd": str((f30 * Decimal("12")).quantize(Decimal("0.01"))),
            }
            rev_ratio_pct: Decimal | None = None
            try:
                rev_resp = await fetch_defillama_fees_summary(entry.defillama_slug, data_type="dailyRevenue")
                if rev_resp.status_code == 200 and isinstance(rev_resp.data, dict):
                    rdata = rev_resp.data
                    r24 = Decimal(str(rdata.get("total24h") or 0)).quantize(Decimal("0.01"))
                    r30 = Decimal(str(rdata.get("total30d") or 0)).quantize(Decimal("0.01"))
                    fee_metrics["revenue_24h_usd"] = str(r24)
                    fee_metrics["revenue_30d_usd"] = str(r30)
                    if f30 > 0:
                        rev_ratio_pct = ((r30 / f30) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)
                        fee_metrics["revenue_to_fees_pct"] = str(rev_ratio_pct)
            except Exception:
                pass

            combined_fee_payload = json.dumps(
                {
                    "fees_sha256": hashlib.sha256(fee_resp.content).hexdigest(),
                    "extracted_metrics": fee_metrics,
                },
                sort_keys=True,
            ).encode("utf-8")
            rid, psha = EvidenceReceipt.make_receipt_id(
                combined_fee_payload, "protocol_economics_audit.py:fees", now_iso
            )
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
                    replay_command=f"curl -s https://api.llama.fi/summary/fees/{entry.defillama_slug}?dataType=dailyFees",
                    extracted_metrics=fee_metrics,
                )
            )
            if rev_ratio_pct is not None and f30 >= Decimal("1000000") and rev_ratio_pct < Decimal("50.0"):
                discrepancies.append(
                    DiscrepancyRecord(
                        discrepancy_id=f"DISC-{entry.slug}-fee-accrual",
                        protocol_slug=entry.slug,
                        domain="economics_tvl",
                        narrative_claim="Headline protocol fees accrue primarily to the protocol treasury or token holders.",
                        verified_reality=(
                            f"LOW_REVENUE_CAPTURE: Only {rev_ratio_pct}% of 30d gross fees (${f30}) accrued as "
                            f"protocol revenue (${fee_metrics['revenue_30d_usd']}) [{rid}]."
                        ),
                        status=DiscrepancyStatus.WARN,
                        severity=DiscrepancySeverity.MEDIUM,
                        receipt_ids=[rid],
                    )
                )
        else:
            rid, psha = EvidenceReceipt.make_receipt_id(
                fee_resp.content or b"{}", "protocol_economics_audit.py:fees", now_iso
            )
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

    # 3. Optional explicit /emission/{slug} paywall check (fails closed to UNVERIFIED on HTTP 402/403)
    if include_emissions_probe:
        try:
            em_resp = await probe_defillama_emissions(entry.defillama_slug)
            rid, psha = EvidenceReceipt.make_receipt_id(
                em_resp.content or b"{}", "protocol_economics_audit.py:emissions", now_iso
            )
            if em_resp.status_code == 200 and isinstance(em_resp.data, dict):
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="protocol_economics_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id="defillama:emissions",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.VERIFIED,
                        raw_payload_sha256=psha,
                        extracted_metrics={"emissions_events_count": str(len(em_resp.data.get("events") or []))},
                    )
                )
            else:
                receipts.append(
                    EvidenceReceipt(
                        receipt_id=rid,
                        canonical_asset=asset,
                        verifier_name="protocol_economics_audit.py",
                        script_sha256=_SCRIPT_SHA,
                        source_id="defillama:emissions",
                        block_or_bar_ts=now_iso,
                        status=EvidenceStatus.UNVERIFIED,
                        failure_reason=f"DefiLlama /emission returned HTTP {em_resp.status_code} (paywalled or unavailable)",
                        raw_payload_sha256=psha,
                    )
                )
        except Exception as exc:
            payload = json.dumps({"error": str(exc)}).encode()
            rid, psha = EvidenceReceipt.make_receipt_id(payload, "protocol_economics_audit.py:emissions", now_iso)
            receipts.append(
                EvidenceReceipt(
                    receipt_id=rid,
                    canonical_asset=asset,
                    verifier_name="protocol_economics_audit.py",
                    script_sha256=_SCRIPT_SHA,
                    source_id="defillama:emissions",
                    block_or_bar_ts=now_iso,
                    status=EvidenceStatus.UNVERIFIED,
                    failure_reason=f"DefiLlama emissions probe error: {type(exc).__name__}: {exc}",
                    raw_payload_sha256=psha,
                )
            )

    return receipts, discrepancies
