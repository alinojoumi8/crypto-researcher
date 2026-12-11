"""Comprehensive unit tests for the Crux Opportunities Engine (Slices 1 & 2)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from crux.daemon.notifier import deliver_opportunity_alert
from crux.ledger.resolver import resolve_open_opportunities
from crux.ledger.scoring import compute_engine_attribution, compute_opportunity_return_metrics
from crux.ledger.store import HashChainLedger
from crux.opportunities.bear_check import run_blind_bear_check
from crux.opportunities.fee_breakouts import evaluate_fee_breakout_signals
from crux.opportunities.hl_whales import (
    aggregate_whale_positions,
    evaluate_hl_whale_and_squeeze_signals,
    select_top_active_profitable_traders,
)
from crux.opportunities.scorer import score_and_merge_signals
from crux.opportunities.universe import (
    RegistryBridge,
    parse_defillama_fee_overview,
    parse_hyperliquid_meta_and_ctxs,
)
from crux.registry import load_registry
from crux.schemas.opportunity import (
    HorizonBucket,
    InvalidationRule,
    LinkageStatus,
    OpportunitySetup,
    OpportunitySubScores,
    SetupDirection,
    SignalEngine,
)
from crux.storage.bitemporal import BiTemporalStore


def test_universe_parsing_and_fail_closed_symbol_bridging() -> None:
    reg = load_registry(Path("crux-vault"))
    bridge = RegistryBridge.from_registry(reg)

    # Exact HL match succeeds
    entry, status = bridge.match_hl_coin("AAVE")
    assert entry is not None and entry.slug == "aave"
    assert status == LinkageStatus.REGISTRY_VERIFIED

    # Unknown / unlinked perp ticker NEVER fuzzy-guesses -> fail-closed PERP_ONLY_UNLINKED
    entry_u, status_u = bridge.match_hl_coin("KPEPE_UNKNOWN_XYZ")
    assert entry_u is None
    assert status_u == LinkageStatus.PERP_ONLY_UNLINKED

    # Native ETH perp MUST NOT collide with LST/control_benchmark entries like cbeth-coinbase (Gap #6)
    entry_eth, status_eth = bridge.match_hl_coin("ETH")
    assert entry_eth is None
    assert status_eth == LinkageStatus.PERP_ONLY_UNLINKED

    # Parse metaAndAssetCtxs with exact Decimal
    payload = [
        {"universe": [{"name": "BTC", "maxLeverage": 40}, {"name": "AAVE", "maxLeverage": 10}, {"name": "THIN", "maxLeverage": 5}]},
        [
            {"markPx": "100000", "prevDayPx": "98000", "dayNtlVlm": "1200000000", "openInterest": "5000", "funding": "0.00001"},
            {"markPx": "250.5", "prevDayPx": "240.0", "dayNtlVlm": "45000000", "openInterest": "80000", "funding": "-0.00025"},
            {"markPx": "1.2", "prevDayPx": "1.2", "dayNtlVlm": "200000", "openInterest": "10000", "funding": "0.0001"},
        ],
    ]
    all_mkts, liq_mkts, btc_px = parse_hyperliquid_meta_and_ctxs(payload)
    assert btc_px == Decimal("100000.000000")
    assert len(all_mkts) == 3
    assert [m.coin for m in liq_mkts] == ["BTC", "AAVE"]  # THIN filtered out (< $5M 24h vol)


def test_hl_whales_aggregation_and_fee_breakouts_scoring() -> None:
    reg = load_registry(Path("crux-vault"))
    bridge = RegistryBridge.from_registry(reg)

    # 1. Leaderboard selection filters unprofitable / small / inactive wallets
    lb = {
        "leaderboardRows": [
            {
                "ethAddress": "0x" + "1" * 40,
                "accountValue": "5000000",
                "windowPerformances": [["week", {"vlm": "50000000"}], ["month", {"pnl": "900000"}]],
            },
            {
                "ethAddress": "0x" + "2" * 40,
                "accountValue": "50000",  # too small
                "windowPerformances": [["week", {"vlm": "50000000"}], ["month", {"pnl": "900000"}]],
            },
            {
                "ethAddress": "0x" + "3" * 40,
                "accountValue": "1000000",
                "windowPerformances": [["week", {"vlm": "50000000"}], ["month", {"pnl": "-200000"}], ["allTime", {"pnl": "-100000"}]],
            },
        ]
    }
    selected = select_top_active_profitable_traders(lb, limit=10)
    assert selected == ["0x" + "1" * 40]

    # 2. Aggregate 4 whales heavily net long AAVE
    states = [
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "10000", "positionValue": "2500000"}}]},
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "8000", "positionValue": "2000000"}}]},
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "6000", "positionValue": "1500000"}}]},
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "-1000", "positionValue": "250000"}}]},
    ]
    aggs = aggregate_whale_positions(states)
    assert "AAVE" in aggs
    assert aggs["AAVE"].long_whales == 3
    assert aggs["AAVE"].short_whales == 1
    assert aggs["AAVE"].skew_pct > Decimal("80")

    all_mkts, liq_mkts, btc_px = parse_hyperliquid_meta_and_ctxs(
        [
            {"universe": [{"name": "BTC", "maxLeverage": 40}, {"name": "AAVE", "maxLeverage": 10}]},
            [
                {"markPx": "100000", "prevDayPx": "99000", "dayNtlVlm": "900000000", "openInterest": "4000", "funding": "0.00001"},
                {"markPx": "250", "prevDayPx": "248", "dayNtlVlm": "65000000", "openInterest": "120000", "funding": "-0.0003"},
            ],
        ]
    )
    hl_signals = evaluate_hl_whale_and_squeeze_signals(
        liquid_markets=liq_mkts,
        whale_aggs=aggs,
        depth_by_coin={"AAVE": Decimal("1800000")},
        bridge=bridge,
        traders_polled=50,
    )
    assert len(hl_signals) == 1
    assert hl_signals[0].asset_symbol == "AAVE"
    assert hl_signals[0].direction == SetupDirection.LONG

    # 3. DefiLlama fee breakout confluence on AAVE (2.4x acceleration) + listing-spike rejection
    _, liq_fees = parse_defillama_fee_overview(
        {
            "protocols": [
                {
                    "slug": "aave-v3",
                    "parentProtocol": "parent#aave",
                    "displayName": "Aave V3",
                    "module": "aave",
                    "category": "Lending",
                    "chains": ["Ethereum"],
                    "total24h": 1200000,
                    "total7d": 7000000,
                    "total14dto7d": 2800000,
                    "total30d": 12000000,
                },
                {
                    "slug": "brand-new-spike",
                    "displayName": "Brand New Spike",
                    "module": "brand-new-spike",
                    "category": "Dexs",
                    "chains": ["Base"],
                    "total24h": 400000,
                    "total7d": 400000,
                    "total14dto7d": 0,  # brand-new listing artifact -> must be rejected!
                    "total30d": 400000,
                },
            ]
        }
    )
    fee_signals = evaluate_fee_breakout_signals(
        liquid_protocols=liq_fees,
        bridge=bridge,
        hl_markets_by_coin=all_mkts,
    )
    assert len(fee_signals) == 1
    assert fee_signals[0].protocol_slug == "aave"

    # 4. Merge & score -> multi-engine confluence pushes AAVE >= 80
    setups = score_and_merge_signals(
        signals=[*hl_signals, *fee_signals],
        btc_benchmark_price_usd=btc_px,
        vault_dir=Path("crux-vault"),
    )
    assert len(setups) == 1
    top = setups[0]
    assert top.primary_engine == SignalEngine.MULTI_ENGINE
    assert top.score >= Decimal("80")
    assert top.sub_scores.confluence_pts == Decimal("12.0")


@pytest.mark.asyncio
async def test_blind_bear_gate_d2_and_ledger_resolution_and_engine_pruning(tmp_path: Path) -> None:
    reg = load_registry(Path("crux-vault"))
    bridge = RegistryBridge.from_registry(reg)
    _, liq_mkts, btc_px = parse_hyperliquid_meta_and_ctxs(
        [
            {"universe": [{"name": "BTC", "maxLeverage": 40}, {"name": "AAVE", "maxLeverage": 10}]},
            [
                {"markPx": "100000", "prevDayPx": "100000", "dayNtlVlm": "900000000", "openInterest": "4000", "funding": "0.00001"},
                {"markPx": "200", "prevDayPx": "195", "dayNtlVlm": "80000000", "openInterest": "180000", "funding": "-0.0003"},
            ],
        ]
    )
    states = [
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "10000", "positionValue": "2000000"}}]},
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "10000", "positionValue": "2000000"}}]},
        {"assetPositions": [{"position": {"coin": "AAVE", "szi": "10000", "positionValue": "2000000"}}]},
    ]
    sigs = evaluate_hl_whale_and_squeeze_signals(
        liquid_markets=liq_mkts,
        whale_aggs=aggregate_whale_positions(states),
        depth_by_coin={"AAVE": Decimal("2500000")},
        bridge=bridge,
        traders_polled=50,
    )
    setups = score_and_merge_signals(signals=sigs, btc_benchmark_price_usd=btc_px, vault_dir=Path("crux-vault"))
    setup = setups[0]
    rcpt_store = {s.receipt.receipt_id: s.receipt for s in sigs}

    # Blind Bear deterministic check passes Gate D2 strictly
    bear_txt, passed_d2 = await run_blind_bear_check(setup, receipt_store=rcpt_store, use_llm=False)
    assert passed_d2 is True
    assert setup.receipt_ids[0] in bear_txt

    # Auto-lock into SQLite + HashChainLedger and grade after horizon expires
    db_path = tmp_path / "crux.db"
    ledger_path = tmp_path / "ledger.jsonl"
    store = BiTemporalStore(db_path)
    ledger = HashChainLedger(ledger_path)

    past_created = datetime.now(timezone.utc) - timedelta(days=4)
    past_resolve = datetime.now(timezone.utc) - timedelta(hours=1)
    locked_setup = setup.model_copy(
        update={
            "bear_risk": bear_txt,
            "bear_gate_d2_passed": passed_d2,
            "created_at_utc": past_created,
            "resolve_at_utc": past_resolve,
            "locked_in_ledger": True,
        }
    )
    rec = ledger.commit_opportunity_setup(locked_setup)
    locked_setup = locked_setup.model_copy(update={"ledger_commit_hash": rec["entry_hash"]})
    store.upsert_opportunity_setup(locked_setup)

    # Grade with AAVE +15% ($200 -> $230) while BTC +5% ($100k -> $105k) => raw +15%, excess +10%, outcome 1
    graded = await resolve_open_opportunities(
        ledger_path=ledger_path,
        db_path=db_path,
        price_overrides={"AAVE": Decimal("230"), "BTC": Decimal("105000")},
    )
    assert len(graded) == 1
    assert graded[0]["raw_return_pct"] == "15.00"
    assert graded[0]["excess_vs_btc_pct"] == "10.00"
    assert graded[0]["outcome"] == 1
    assert ledger.verify_chain() == 2

    # Verify SHORT return math: token -10% ($100 -> $90) while BTC +2% ($100k -> $102k) => raw +10%, excess +8%, win!
    s_raw, s_ex, s_out = compute_opportunity_return_metrics(
        direction="SHORT / FADE",
        entry_price_usd=Decimal("100"),
        exit_price_usd=Decimal("90"),
        btc_entry_price_usd=Decimal("100000"),
        btc_exit_price_usd=Decimal("102000"),
    )
    assert s_raw == Decimal("10.00")
    assert s_ex == Decimal("8.00")
    assert s_out == 1

    # Verify PROBATION / PRUNE status when n >= 15 and avg_excess < 0
    fake_commits = [{"setup_id": f"S-{i}", "primary_engine": "hl_whales"} for i in range(15)]
    fake_resolutions = [
        {"setup_id": f"S-{i}", "primary_engine": "hl_whales", "raw_return_pct": "-2.00", "excess_vs_btc_pct": "-3.50", "outcome": 0}
        for i in range(15)
    ]
    attrib = compute_engine_attribution(fake_commits, fake_resolutions)
    hl_row = next(r for r in attrib if r.engine == "hl_whales")
    assert hl_row.resolved_calls == 15
    assert hl_row.avg_excess_vs_btc_pct == Decimal("-3.50")
    assert hl_row.status == "PROBATION / PRUNE"


@pytest.mark.asyncio
async def test_telegram_opportunity_alert_score_cap_and_24h_cooldown(tmp_path: Path) -> None:
    store = BiTemporalStore(tmp_path / "crux.db")
    now = datetime.now(timezone.utc)

    def _mk(sym: str, score: str) -> OpportunitySetup:
        return OpportunitySetup(
            setup_id=f"OPP-{sym}-{score}",
            asset_symbol=sym,
            protocol_slug=sym.lower(),
            display_name=sym,
            linkage_status=LinkageStatus.REGISTRY_VERIFIED,
            direction=SetupDirection.LONG,
            primary_engine=SignalEngine.HL_WHALES,
            engines_fired=[SignalEngine.HL_WHALES],
            score=Decimal(score),
            sub_scores=OpportunitySubScores(whale_skew_pts=Decimal("45")),
            horizon=HorizonBucket.SQUEEZE_3D,
            reference_price_usd=Decimal("100"),
            btc_benchmark_price_usd=Decimal("100000"),
            why_now="Top whales net long [E-0123456789ab].",
            invalidation=InvalidationRule(
                condition="Whales flip net short",
                metric="whale_skew_pct",
                threshold_value="< 0%",
                horizon_days=3,
            ),
            bear_risk="Whales can unwind intraday [E-0123456789ab].",
            bear_gate_d2_passed=True,
            receipt_ids=["E-0123456789ab"],
            venue_links={"hyperliquid": f"https://app.hyperliquid.xyz/trade/{sym}"},
            created_at_utc=now,
            resolve_at_utc=now + timedelta(days=3),
        )

    # 1. Score 75 (< 80) must be suppressed
    r_low = await deliver_opportunity_alert(setup=_mk("SOL", "75.0"), store=store, dry_run=True, now=now)
    assert r_low.suppressed_reason and "score_below_80" in r_low.suppressed_reason

    # 2. First 3 distinct tokens >= 80 succeed
    r1 = await deliver_opportunity_alert(setup=_mk("AAVE", "85.0"), store=store, dry_run=True, now=now)
    assert r1.suppressed_reason is None
    assert r1.word_count <= 120

    # 3. Same token (AAVE) within 24h is suppressed by cooldown
    r_dup = await deliver_opportunity_alert(setup=_mk("AAVE", "88.0"), store=store, dry_run=True, now=now)
    assert r_dup.suppressed_reason and "token_24h_cooldown" in r_dup.suppressed_reason

    # 4. Second and third distinct tokens succeed -> hits hard 3/day cap
    r2 = await deliver_opportunity_alert(setup=_mk("HYPE", "84.0"), store=store, dry_run=True, now=now)
    r3 = await deliver_opportunity_alert(setup=_mk("ARB", "82.0"), store=store, dry_run=True, now=now)
    assert r2.suppressed_reason is None and r3.suppressed_reason is None

    # 5. Fourth distinct token same UTC day MUST be blocked by 3/day hard cap!
    r4 = await deliver_opportunity_alert(setup=_mk("UNI", "91.0"), store=store, dry_run=True, now=now)
    assert r4.suppressed_reason and "daily_cap_reached" in r4.suppressed_reason


def test_cex_flows_duckdb_excludes_internal_exchange_sweeps() -> None:
    """Slice 4 & Gap #4: Internal CEX-to-CEX sweeps must be excluded from net CEX inflow/outflow."""
    from crux.opportunities.cex_flows import aggregate_cex_flows_duckdb, load_cex_hot_wallets

    eth_wallets = load_cex_hot_wallets(chain_id="eip155:1", vault_dir=Path("crux-vault"))
    sol_wallets = load_cex_hot_wallets(chain_id="solana:mainnet-beta", vault_dir=Path("crux-vault"))
    assert len(eth_wallets) >= 5
    assert len(sol_wallets) >= 3

    binance = "0x28c6c06298d514db089934071355e5743bf21d60"
    coinbase = "0xa9d1e08c7793af67e9d92fe308d5697fb81d3e43"
    whale = "0x1111111111111111111111111111111111111111"

    def _pad(addr: str) -> str:
        return "0x" + addr.removeprefix("0x").zfill(64)

    # 1000 tokens (6 decimals) = 1_000_000_000 = 0x3b9aca00
    logs = [
        # External whale deposits 1,000 tokens into Binance -> CEX_INFLOW
        {"block_number": 100, "topics": ["0x0", _pad(whale), _pad(binance)], "data": hex(1_000 * 10**6)},
        # External whale withdraws 200 tokens from Coinbase -> CEX_OUTFLOW
        {"block_number": 101, "topics": ["0x0", _pad(coinbase), _pad(whale)], "data": hex(200 * 10**6)},
        # Internal Binance -> Coinbase sweep of 50,000 tokens -> MUST BE EXCLUDED!
        {"block_number": 102, "topics": ["0x0", _pad(binance), _pad(coinbase)], "data": hex(50_000 * 10**6)},
    ]
    res = aggregate_cex_flows_duckdb(logs=logs, decimals=6, cex_addresses={binance, coinbase})
    assert res.inflow_tokens == Decimal("1000.0000")
    assert res.outflow_tokens == Decimal("200.0000")
    assert res.net_inflow_tokens == Decimal("800.0000")
    assert res.external_transfer_count == 2
    assert res.excluded_internal_sweeps_count == 1
    assert res.excluded_internal_sweeps_tokens == Decimal("50000.0000")
    assert res.flow_bias == "NET_INFLOW_SELL_PRESSURE"


@pytest.mark.asyncio
async def test_coderabbit_hardening_idempotent_resolution_staleness_and_alert_gate_d2(tmp_path: Path) -> None:
    """Verify idempotent ledger resolution, >48h staleness guard, malformed-row isolation, and Gate D2 alert block."""
    db_path = tmp_path / "crux.db"
    ledger_path = tmp_path / "ledger.jsonl"
    store = BiTemporalStore(db_path)
    ledger = HashChainLedger(ledger_path)
    now = datetime.now(timezone.utc)

    def _mk(sid: str, sym: str, *, resolve_at: datetime, ref_px: str = "100", d2_ok: bool = True) -> OpportunitySetup:
        return OpportunitySetup(
            setup_id=sid,
            asset_symbol=sym,
            protocol_slug=None,
            display_name=sym,
            linkage_status=LinkageStatus.PERP_ONLY_UNLINKED,
            direction=SetupDirection.LONG,
            primary_engine=SignalEngine.HL_WHALES,
            engines_fired=[SignalEngine.HL_WHALES],
            score=Decimal("85.0"),
            sub_scores=OpportunitySubScores(whale_skew_pts=Decimal("50")),
            horizon=HorizonBucket.SQUEEZE_3D,
            reference_price_usd=Decimal(ref_px),
            btc_benchmark_price_usd=Decimal("100000"),
            why_now="Whales net long [E-0123456789ab].",
            invalidation=InvalidationRule(condition="Skew < 0%", metric="whale_skew_pct", threshold_value="< 0%", horizon_days=3),
            bear_risk="Intraday reversal risk [E-0123456789ab].",
            bear_gate_d2_passed=d2_ok,
            receipt_ids=["E-0123456789ab"],
            venue_links={},
            locked_in_ledger=True,
            created_at_utc=resolve_at - timedelta(days=3),
            resolve_at_utc=resolve_at,
        )

    # 1. Setup already committed & resolved in ledger, yet still OPEN in SQLite (simulates crash before DB update)
    dup_setup = _mk("OPP-DUP-001", "AAVE", resolve_at=now - timedelta(hours=2))
    ledger.commit_opportunity_setup(dup_setup)
    ledger.commit_opportunity_resolution(
        setup_id="OPP-DUP-001",
        primary_engine="hl_whales",
        asset_symbol="AAVE",
        direction="LONG SETUP",
        horizon="3d",
        entry_price_usd="100",
        exit_price_usd="110",
        btc_entry_price_usd="100000",
        btc_exit_price_usd="102000",
        raw_return_pct="10.00",
        excess_vs_btc_pct="8.00",
        outcome=1,
        evidence_receipt_id="E-aaaaaaaaaaaa",
    )
    store.upsert_opportunity_setup(dup_setup)

    # 2. Stale setup (> 48h overdue) -> must be marked STALE, never graded
    stale_setup = _mk("OPP-STALE-002", "SOL", resolve_at=now - timedelta(hours=72))
    store.upsert_opportunity_setup(stale_setup)

    # 3. Malformed zero-price row -> must be skipped without blocking valid rows
    bad_setup = _mk("OPP-ZERO-003", "BAD", resolve_at=now - timedelta(hours=1), ref_px="0")
    store.upsert_opportunity_setup(bad_setup)

    # 4. Healthy due setup -> graded cleanly
    ok_setup = _mk("OPP-OK-004", "HYPE", resolve_at=now - timedelta(hours=1), ref_px="50")
    ledger.commit_opportunity_setup(ok_setup)
    store.upsert_opportunity_setup(ok_setup)

    graded = await resolve_open_opportunities(
        ledger_path=ledger_path,
        db_path=db_path,
        now=now,
        price_overrides={"HYPE": Decimal("60"), "AAVE": Decimal("999"), "BTC": Decimal("100000")},
    )
    # Only OPP-OK-004 newly graded; OPP-DUP-001 reconciled idempotently without duplicate ledger commit!
    assert [g["setup_id"] for g in graded] == ["OPP-OK-004"]
    _, all_res = ledger.list_opportunity_commits_and_resolutions()
    assert len([r for r in all_res if r["setup_id"] == "OPP-DUP-001"]) == 1
    assert len(store.list_opportunity_setups(status="STALE", limit=10)) == 1

    # 5. Alert fails closed when bear_gate_d2_passed=False, AND dry-run alerts don't burn live Telegram cap
    unverified_setup = _mk("OPP-UNV-005", "ARB", resolve_at=now + timedelta(days=3), d2_ok=False)
    res_unv = await deliver_opportunity_alert(setup=unverified_setup, store=store, dry_run=True, now=now)
    assert res_unv.suppressed_reason == "gate_d2_bear_not_verified"

    res_dry = await deliver_opportunity_alert(setup=ok_setup, store=store, dry_run=True, now=now)
    assert res_dry.suppressed_reason is None
    assert store.count_opportunity_alerts_today(include_dry_run=False) == 0
    assert store.count_opportunity_alerts_today(include_dry_run=True) == 1
