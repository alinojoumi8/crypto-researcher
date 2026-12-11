"""Phase 2 Unit & Security Boundary Tests (CRUX-10 through CRUX-16, Gates V1.1, V3.1, V4.1, V6.4, A6)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from crux.agents.crux_court import run_crux_court
from crux.agents.wiki_patcher import apply_surgical_wiki_patch
from crux.daemon.filter_pipeline import MaterialityFilterPipeline, WatchEvent, is_cex_internal_sweep
from crux.daemon.notifier import deliver_delta_brief
from crux.proxy.clients.tradoor_sidecar import (
    TradoorBoundaryError,
    fetch_tradoor_sidecar_snapshot,
    validate_tradoor_readonly_route,
)
from crux.proxy.x402_guard import X402PolicyError, X402SpendGuard
from crux.registry import load_registry
from crux.schemas.claims import BiTemporalClaim
from crux.schemas.receipts import EvidenceReceipt, EvidenceStatus
from crux.security.prior_masker import mask_user_query
from crux.storage.bitemporal import BiTemporalStore


def _sample_receipt(slug: str = "aave", rid: str = "E-aaaaaaaaaaaa", tvl: str = "12000000000.00") -> EvidenceReceipt:
    reg = load_registry(Path("crux-vault"))
    return EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=reg[slug].to_canonical_asset(),
        verifier_name="protocol_economics_audit.py",
        script_sha256="a" * 64,
        source_id="defillama_free:protocol",
        block_or_bar_ts="2026-12-02T20:00:00Z",
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256="b" * 64,
        extracted_metrics={"net_deduplicated_tvl_usd": tvl},
    )


def test_bitemporal_claim_supersession_and_history(tmp_path: Path) -> None:
    store = BiTemporalStore(tmp_path / "crux.db")
    t0 = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 12, 2, 0, 0, tzinfo=timezone.utc)

    store.record_claim(
        BiTemporalClaim(
            claim_id="CLM-1",
            protocol_slug="aave",
            claim_key="net_deduplicated_tvl_usd",
            claim_value="15000000000.00",
            receipt_ids=["E-111111111111"],
            valid_from_utc=t0,
            ingested_at_utc=t0,
        )
    )
    store.record_claim(
        BiTemporalClaim(
            claim_id="CLM-2",
            protocol_slug="aave",
            claim_key="net_deduplicated_tvl_usd",
            claim_value="12000000000.00",
            receipt_ids=["E-222222222222"],
            valid_from_utc=t1,
            ingested_at_utc=t1,
        )
    )

    active = store.get_active_claim("aave", "net_deduplicated_tvl_usd")
    assert active is not None and active.claim_id == "CLM-2" and active.valid_to_utc is None

    history = store.list_claim_history("aave", "net_deduplicated_tvl_usd")
    assert len(history) == 2
    assert history[0].valid_to_utc == t1
    assert history[0].superseded_by == "CLM-2"


def test_4_stage_filter_pipeline_cex_coalesce_beta_z_cap_and_security_bypass(tmp_path: Path) -> None:
    """CRUX-12 & Gate V6.4: Suppresses CEX sweeps, 15m bursts, macro-beta noise, low-z, and >5/day; admits security critical."""
    assert is_cex_internal_sweep("Coinbase Prime Hot 4", "Fireblocks Vault") is True
    assert is_cex_internal_sweep("Foundation Vesting Escrow", "Binance Deposit") is False

    store = BiTemporalStore(tmp_path / "crux.db")
    pipe = MaterialityFilterPipeline(store, coalesce_window_sec=900, min_materiality_z=3.0, daily_alert_cap=2)
    rcpt = _sample_receipt()
    t0 = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)

    # 1. CEX internal sweep -> SUPPRESSED
    ev_cex = WatchEvent(
        event_id="EV-cex",
        protocol_slug="aave",
        domain="supply_flow",
        claim_key="outflow",
        new_value="500000",
        materiality_z=6.0,
        receipt=rcpt,
        from_label="Coinbase Prime",
        to_label="Binance Cold Wallet",
        observed_at_utc=t0,
    )
    d_cex = pipe.evaluate(ev_cex, now=t0)
    assert not d_cex.admitted and d_cex.reason == "CEX_CUSTODIAN_INTERNAL_SWEEP"

    # 2. Macro-beta explained move (BTC -5%, asset -6%, beta 1.2 -> 0% idiosyncratic excess) -> SUPPRESSED
    ev_beta = WatchEvent(
        event_id="EV-beta",
        protocol_slug="aave",
        domain="economics_tvl",
        claim_key="net_deduplicated_tvl_usd",
        new_value="12000000000.00",
        materiality_z=4.2,
        receipt=rcpt,
        btc_delta_pct=-5.0,
        asset_delta_pct=-6.0,
        beta_to_btc=1.2,
        observed_at_utc=t0,
    )
    d_beta = pipe.evaluate(ev_beta, now=t0)
    assert not d_beta.admitted and "MACRO_BETA_EXPLAINED" in d_beta.reason

    # 3. Low-z noise -> SUPPRESSED
    ev_lowz = WatchEvent(
        event_id="EV-lowz",
        protocol_slug="aave",
        domain="economics_tvl",
        claim_key="net_deduplicated_tvl_usd",
        new_value="12000000000.00",
        materiality_z=1.8,
        receipt=rcpt,
        observed_at_utc=t0,
    )
    assert not pipe.evaluate(ev_lowz, now=t0).admitted

    # 4. Genuine idiosyncratic material event -> ADMITTED
    ev_good = WatchEvent(
        event_id="EV-good1",
        protocol_slug="aave",
        domain="economics_tvl",
        claim_key="net_deduplicated_tvl_usd",
        new_value="12000000000.00",
        materiality_z=5.5,
        receipt=rcpt,
        btc_delta_pct=1.0,
        asset_delta_pct=-22.0,
        observed_at_utc=t0,
    )
    d_good = pipe.evaluate(ev_good, now=t0)
    assert d_good.admitted and d_good.escalate_to_court is True

    # 5. Repeat inside 15 minutes -> COALESCED
    ev_burst = ev_good.model_copy(update={"event_id": "EV-burst", "observed_at_utc": t0 + timedelta(minutes=5)})
    d_burst = pipe.evaluate(ev_burst, now=t0 + timedelta(minutes=5))
    assert not d_burst.admitted and "COALESCED" in d_burst.reason

    # 6. Security-critical proxy upgrade bypasses cooldown & daily cap -> ADMITTED
    store.record_alert(alert_id="A1", protocol_slug="aave", domain="economics_tvl", channel="dry", brief_text="x", receipt_ids=[rcpt.receipt_id], emitted_at_utc=t0)
    store.record_alert(alert_id="A2", protocol_slug="lido", domain="economics_tvl", channel="dry", brief_text="y", receipt_ids=[rcpt.receipt_id], emitted_at_utc=t0)
    ev_sec = WatchEvent(
        event_id="EV-sec",
        protocol_slug="aave",
        domain="admin_proxy",
        claim_key="eip1967_implementation",
        old_value="0x1111",
        new_value="0x9999",
        severity="CRITICAL",
        materiality_z=10.0,
        is_security_critical=True,
        receipt=rcpt,
        observed_at_utc=t0 + timedelta(minutes=2),
    )
    d_sec = pipe.evaluate(ev_sec, now=t0 + timedelta(minutes=2))
    assert d_sec.admitted and d_sec.reason == "SECURITY_CRITICAL_BYPASS"


@pytest.mark.asyncio
async def test_fastpath_wiki_patcher_is_unconditionally_gated_by_gate_d2(tmp_path: Path) -> None:
    """CRUX-13 & Red-Team P0 Seal (V1.1): FastPath CANNOT write to DB or dossier if Gate D2 fails."""
    reg = load_registry(Path("crux-vault"))
    entry = reg["aave"]
    store = BiTemporalStore(tmp_path / "crux.db")
    vault = tmp_path / "vault"
    proto_dir = vault / "protocols" / "aave"
    proto_dir.mkdir(parents=True)
    dossier = proto_dir / "dossier.md"
    dossier.write_text("# Aave Dossier\n", encoding="utf-8")

    rcpt = _sample_receipt(tvl="12000000000.00")
    ev = WatchEvent(
        event_id="EV-patch",
        protocol_slug="aave",
        domain="economics_tvl",
        claim_key="net_deduplicated_tvl_usd",
        old_value="15000000000.00",
        new_value="12000000000.00",
        materiality_z=4.0,
        receipt=rcpt,
    )

    # Hallucinated FastPath draft -> MUST FAIL CLOSED with ZERO DB/dossier writes
    bad = await apply_surgical_wiki_patch(
        entry=entry,
        event=ev,
        store=store,
        vault_dir=vault,
        custom_draft_override="- Aave TVL mysteriously jumped to $999,000,000,000.00 today!",
    )
    assert bad.committed is False
    assert store.get_active_claim("aave", "net_deduplicated_tvl_usd") is None
    assert "Live Watchdog Deltas" not in dossier.read_text(encoding="utf-8")

    # Deterministic receipt-backed FastPath draft -> PASSES Gate D2, commits claim, updates dossier, delivers <=120w alert
    good = await apply_surgical_wiki_patch(entry=entry, event=ev, store=store, vault_dir=vault, use_llm=False)
    assert good.committed is True and good.dossier_updated is True and good.word_count <= 120
    assert store.get_active_claim("aave", "net_deduplicated_tvl_usd") is not None
    assert "Live Watchdog Deltas" in dossier.read_text(encoding="utf-8")

    deliv = await deliver_delta_brief(
        protocol_slug="aave",
        domain="economics_tvl",
        brief_text=good.brief_text,
        receipt_ids=[rcpt.receipt_id],
        store=store,
        dry_run=True,
    )
    assert deliv.word_count <= 120 and store.count_recent_alerts(hours=24) == 1
    # Verify plain-English Telegram formatting (zero raw snake_case keys or backticks)
    assert "net_deduplicated_tvl_usd" not in good.brief_text
    assert "`" not in good.brief_text
    assert "Real TVL" in good.brief_text
    assert "Why it matters:" in good.brief_text

    # Verify M-suffix USD formatting ($2.000M -> $1.000M) also clears Universal Gate D2 cleanly
    rcpt_m = _sample_receipt(tvl="1000000.00")
    ev_m = WatchEvent(
        event_id="EV-patch-m",
        protocol_slug="aave",
        domain="economics_tvl",
        claim_key="net_deduplicated_tvl_usd",
        old_value="2000000.00",
        new_value="1000000.00",
        materiality_z=4.0,
        receipt=rcpt_m,
    )
    good_m = await apply_surgical_wiki_patch(entry=entry, event=ev_m, store=store, vault_dir=vault, use_llm=False)
    assert good_m.committed is True and "$1.000M" in good_m.brief_text


def test_watchdog_directional_noise_filter_suppresses_benign_improvements_and_tiny_funding() -> None:
    """Ensure benign depth/slippage improvements & routine +/-1 bps funding noise never spam Telegram."""
    from crux.daemon.watchers import _is_material_directional_change

    # Orderbook depth improving ($37K -> $55K) -> suppressed; sharp drop (-55%) -> admitted
    assert _is_material_directional_change("cex_depth_plus_minus_2pct_usd", "37381.89", "55505.31", Decimal("48.5")) is False
    assert _is_material_directional_change("cex_depth_plus_minus_2pct_usd", "114894.27", "51613.88", Decimal("-55.1")) is True

    # Slippage improving (387 -> 202 bps) -> suppressed; sharp worsening (335 -> 610 bps) -> admitted
    assert _is_material_directional_change("sell_impact_250k_bps", "387.9", "202.9", Decimal("-47.7")) is False
    assert _is_material_directional_change("sell_impact_250k_bps", "335.3", "610.9", Decimal("82.2")) is True

    # Tiny routine funding wiggle (-0.77 -> -1.43 bps) -> suppressed; extreme funding (0.5 -> -6.2 bps) -> admitted
    assert _is_material_directional_change("hl_funding_8h_bps", "-0.77", "-1.43", Decimal("85.7")) is False
    assert _is_material_directional_change("hl_funding_8h_bps", "0.50", "-6.20", Decimal("-1340.0")) is True


def test_x402_proxy_spend_guard_and_tradoor_readonly_boundary() -> None:
    """CRUX-15 (V3.1) & CRUX-16 (A1/A6)."""
    guard = X402SpendGuard(max_call_usd=Decimal("0.25"), max_daily_usd=Decimal("0.40"), disposable_wallet_balance_usd=Decimal("25.00"))
    auth = guard.authorize_payment(url="https://api.allium.so/v1/sql", demanded_usd="0.20")
    assert auth.daily_spent_after_usd == Decimal("0.20")

    # Rejects >$0.25/call
    with pytest.raises(X402PolicyError, match="per-call"):
        guard.authorize_payment(url="https://api.allium.so/v1/sql", demanded_usd="0.30")
    # Rejects unlisted attacker HTTP 402 drain URL
    with pytest.raises(X402PolicyError, match="not in allow_hosts"):
        guard.authorize_payment(url="https://attacker-drain.xyz/402", demanded_usd="0.01")
    # Rejects breaching daily cap ($0.20 + $0.25 > $0.40)
    with pytest.raises(X402PolicyError, match="daily cap"):
        guard.authorize_payment(url="https://public-api.birdeye.so/defi/price", demanded_usd="0.25")

    # Tradoor read-only allow-list vs permanently killed write routes
    assert validate_tradoor_readonly_route("/api/heatmap") == "/api/heatmap"
    for killed_route in ("/api/alerts", "/api/drawings", "/api/journal", "/api/training", "/api/scripts", "/api/admin/stats"):
        with pytest.raises(TradoorBoundaryError):
            validate_tradoor_readonly_route(killed_route)


@pytest.mark.asyncio
async def test_tradoor_disabled_sidecar_fails_closed_and_court_enforces_cross_model() -> None:
    reg = load_registry(Path("crux-vault"))
    entry = reg["aave"]

    # Disabled Tradoor sidecar cleanly emits UNVERIFIED
    rcpt = await fetch_tradoor_sidecar_snapshot(entry, route="/api/heatmap", sidecar_url="")
    assert rcpt.status == EvidenceStatus.UNVERIFIED

    # Crux Court refuses identical bench and judge models (Gate V4.1)
    masked = mask_user_query(protocol_slug="aave", canonical_asset=entry.to_canonical_asset())
    with pytest.raises(ValueError, match="Cross-Model Judge separation violated"):
        await run_crux_court(
            entry=entry,
            masked=masked,
            receipts=[_sample_receipt()],
            discrepancies=[],
            bench_model="deepseek-v4-1-flash-uncensored",
            judge_model="deepseek-v4-1-flash-uncensored",
        )
