"""Tier-0 $0-LLM Deterministic Watchers (CRUX-11) — polls protocols and diffs against bi-temporal state."""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ..registry import ProtocolEntry, load_registry
from ..schemas.claims import BiTemporalClaim
from ..schemas.receipts import EvidenceReceipt, EvidenceStatus
from ..storage.bitemporal import BiTemporalStore
from ..verifiers.evm_proxy_admin_audit import run_evm_proxy_admin_audit
from ..verifiers.exit_liquidity_audit import run_exit_liquidity_audit
from ..verifiers.protocol_economics_audit import run_protocol_economics_audit
from ..verifiers.solana_mint_authority_audit import run_solana_mint_authority_audit
from .filter_pipeline import FilterDecision, MaterialityFilterPipeline, WatchEvent


@dataclass(frozen=True)
class WatchCycleOutcome:
    protocol_slug: str
    receipts_collected: int
    seeded_claims: int
    events_generated: int
    admitted_events: list[tuple[WatchEvent, FilterDecision]]


def _make_event_id(slug: str, claim_key: str, receipt_id: str) -> str:
    h = hashlib.sha256(f"{slug}:{claim_key}:{receipt_id}".encode()).hexdigest()[:12]
    return f"EV-{h}"


def _make_claim_id(slug: str, claim_key: str, receipt_id: str) -> str:
    h = hashlib.sha256(f"claim:{slug}:{claim_key}:{receipt_id}".encode()).hexdigest()[:12]
    return f"CLM-{h}"


def _pct_delta(old_s: str, new_s: str) -> float | None:
    try:
        old_v = Decimal(old_s)
        new_v = Decimal(new_s)
        if old_v == 0:
            return None
        return float(((new_v - old_v) / abs(old_v)) * Decimal("100"))
    except (InvalidOperation, ValueError):
        return None


def _compare_and_build_events(
    entry: ProtocolEntry,
    receipt: EvidenceReceipt,
    store: BiTemporalStore,
) -> tuple[int, list[WatchEvent]]:
    """Diff a fresh VERIFIED receipt against active bi-temporal claims; seed baseline silently if unseen."""
    if receipt.status != EvidenceStatus.VERIFIED:
        return 0, []

    store.upsert_receipt(receipt)
    seeded = 0
    events: list[WatchEvent] = []
    now = datetime.now(timezone.utc)

    # Tracked high-signal claim keys per verifier
    watched_keys: list[tuple[str, str, bool]] = []  # (metric_key, domain, is_security_critical)
    if receipt.verifier_name == "evm_proxy_admin_audit.py":
        for k in ("eip1967_implementation", "eip1967_admin", "safe_threshold", "source_verified_any"):
            if k in receipt.extracted_metrics:
                watched_keys.append((k, "admin_proxy", True))
    elif receipt.verifier_name == "solana_mint_authority_audit.py":
        for k in ("mint_authority_active", "freeze_authority_active", "extension_count"):
            if k in receipt.extracted_metrics:
                watched_keys.append((k, "solana_mint", True))
    elif receipt.verifier_name == "protocol_economics_audit.py":
        for k in ("net_deduplicated_tvl_usd", "fees_24h_usd"):
            if k in receipt.extracted_metrics:
                watched_keys.append((k, "economics_tvl", False))
    elif receipt.verifier_name == "exit_liquidity_audit.py":
        for k in ("sell_impact_250k_bps", "cex_depth_plus_minus_2pct_usd"):
            if k in receipt.extracted_metrics:
                watched_keys.append((k, "exit_liquidity", False))

    for metric_key, domain, is_sec in watched_keys:
        new_val = receipt.extracted_metrics[metric_key]
        prior = store.get_active_claim(entry.slug, metric_key)
        if prior is None:
            # First-seen baseline: seed quietly at $0 LLM cost without alert spam
            store.record_claim(
                BiTemporalClaim(
                    claim_id=_make_claim_id(entry.slug, metric_key, receipt.receipt_id),
                    protocol_slug=entry.slug,
                    claim_key=metric_key,
                    claim_value=new_val,
                    receipt_ids=[receipt.receipt_id],
                    valid_from_utc=now,
                    ingested_at_utc=now,
                )
            )
            seeded += 1
            continue

        if prior.claim_value == new_val:
            continue

        if is_sec:
            z_score = 10.0
            severity = "CRITICAL"
            delta_pct = None
        else:
            delta_pct = _pct_delta(prior.claim_value, new_val)
            # Conservative z-score approximation: 5% normal 1-poll std dev -> 15% move = z=3.0
            z_score = abs(delta_pct) / 5.0 if delta_pct is not None else 3.5
            severity = "HIGH" if z_score >= 5.0 else "MEDIUM"

        events.append(
            WatchEvent(
                event_id=_make_event_id(entry.slug, metric_key, receipt.receipt_id),
                protocol_slug=entry.slug,
                domain=domain,
                claim_key=metric_key,
                old_value=prior.claim_value,
                new_value=new_val,
                severity=severity,
                materiality_z=round(z_score, 2),
                is_security_critical=is_sec,
                trigger_crux_court=is_sec or z_score >= 5.0,
                receipt=receipt,
                asset_delta_pct=delta_pct,
                observed_at_utc=now,
            )
        )

    return seeded, events


async def poll_protocol_once(
    entry: ProtocolEntry,
    *,
    store: BiTemporalStore,
    pipeline: MaterialityFilterPipeline,
    vault_dir: Path = Path("crux-vault"),
) -> WatchCycleOutcome:
    """Run one deterministic $0-LLM poll cycle for a single protocol."""
    receipts: list[EvidenceReceipt] = []
    if entry.chain_id.startswith("solana:"):
        r_sol, _ = await run_solana_mint_authority_audit(entry)
        receipts.append(r_sol)
    else:
        r_evm, _ = await run_evm_proxy_admin_audit(entry)
        receipts.append(r_evm)

    r_econ, _ = await run_protocol_economics_audit(entry)
    receipts.extend(r_econ)
    r_liq, _ = await run_exit_liquidity_audit(entry)
    receipts.append(r_liq)

    # Persist fresh receipts to vault so Gate D2 can verify any emitted Delta Brief
    rcpt_dir = vault_dir / "protocols" / entry.slug / "receipts"
    rcpt_dir.mkdir(parents=True, exist_ok=True)
    for r in receipts:
        (rcpt_dir / f"{r.receipt_id}.json").write_text(r.model_dump_json(indent=2), encoding="utf-8")

    seeded_total = 0
    all_events: list[WatchEvent] = []
    for r in receipts:
        seeded, evs = _compare_and_build_events(entry, r, store)
        seeded_total += seeded
        all_events.extend(evs)

    admitted: list[tuple[WatchEvent, FilterDecision]] = []
    for ev in all_events:
        dec = pipeline.evaluate(ev)
        if dec.admitted:
            admitted.append((ev, dec))

    return WatchCycleOutcome(
        protocol_slug=entry.slug,
        receipts_collected=len(receipts),
        seeded_claims=seeded_total,
        events_generated=len(all_events),
        admitted_events=admitted,
    )


async def run_watch_cycle(
    *,
    store: BiTemporalStore,
    pipeline: MaterialityFilterPipeline,
    vault_dir: Path = Path("crux-vault"),
    slugs: list[str] | None = None,
    max_concurrency: int = 4,
) -> list[WatchCycleOutcome]:
    """Execute one bounded-concurrency $0-LLM watch sweep across selected (or all) protocols."""
    reg = load_registry(vault_dir)
    targets = [reg[s] for s in slugs if s in reg] if slugs else list(reg.values())
    sem = asyncio.Semaphore(max_concurrency)

    async def _guarded(entry: ProtocolEntry) -> WatchCycleOutcome:
        async with sem:
            return await poll_protocol_once(entry, store=store, pipeline=pipeline, vault_dir=vault_dir)

    return list(await asyncio.gather(*(_guarded(e) for e in targets)))
