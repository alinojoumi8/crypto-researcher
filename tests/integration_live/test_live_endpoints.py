"""Mandatory Live External Integration CI Suite (Gate V7.2 — ZERO MOCKS).

Executes real network probes against live EVM RPC, Solana RPC, Sourcify v2, DefiLlama Free (200 & 402),
Hyperliquid L2 book, and Polymarket Gamma API, proving end-to-end receipt generation and Gate D2 pass.
"""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

import pytest

from crux.gates.citation_linter import lint_markdown_output
from crux.ledger.oracle_templates import evaluate_oracle_template
from crux.ledger.resolver import _fetch_live_observation
from crux.llm import load_local_env
from crux.proxy.clients.narrative import collect_quarantined_narratives
from crux.ratchet.baselines import (
    fetch_deribit_implied_prob,
    fetch_kalshi_baseline,
    fetch_polymarket_baseline,
)
from crux.registry import load_registry
from crux.schemas.forecast import (
    GovernanceProposalOracle,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
    RelativeReturnOracle,
)
from crux.schemas.receipts import EvidenceStatus
from crux.security.ssrf import safe_http_get
from crux.verifiers.evm_proxy_admin_audit import _check_safe_multisig, run_evm_proxy_admin_audit
from crux.verifiers.exit_liquidity_audit import run_exit_liquidity_audit
from crux.verifiers.github_governance_audit import run_github_governance_audit
from crux.verifiers.protocol_economics_audit import run_protocol_economics_audit
from crux.verifiers.solana_mint_authority_audit import run_solana_mint_authority_audit


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_evm_usdc_6_decimals_and_eip1967_proxy() -> None:
    """Live Ethereum RPC + Sourcify v2: USDC must return decimals=6 and an active EIP-1967 implementation."""
    reg = load_registry(Path("crux-vault"))
    receipt, discs = await run_evm_proxy_admin_audit(reg["usdc-ethereum"])
    assert receipt.status == EvidenceStatus.VERIFIED, f"Unexpected failure: {receipt.failure_reason}"
    assert receipt.extracted_metrics.get("live_decimals") == "6"
    assert receipt.extracted_metrics.get("is_upgradeable_proxy") == "true"
    assert receipt.extracted_metrics.get("eip1967_implementation", "").startswith("0x")
    assert len(discs) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_solana_pyusd_token2022_extensions() -> None:
    """Live Solana Mainnet RPC: PYUSD mint must be detected as Token-2022 with live decimals=6 & extensions."""
    reg = load_registry(Path("crux-vault"))
    receipt, discs = await run_solana_mint_authority_audit(reg["pyusd-solana"])
    assert receipt.status == EvidenceStatus.VERIFIED, f"Unexpected failure: {receipt.failure_reason}"
    assert receipt.extracted_metrics.get("is_token_2022") == "true"
    assert receipt.extracted_metrics.get("live_decimals") == "6"
    assert int(receipt.extracted_metrics.get("extension_count", "0")) >= 1
    assert len(discs) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_defillama_free_200_and_emissions_402_fail_closed() -> None:
    """Live DefiLlama Free: Aave TVL & fees return VERIFIED; /emissions returns HTTP 402 paywall cleanly."""
    reg = load_registry(Path("crux-vault"))
    receipts, _ = await run_protocol_economics_audit(reg["aave"])
    assert len(receipts) == 2
    assert all(r.status == EvidenceStatus.VERIFIED for r in receipts)
    tvl_r = receipts[0]
    assert float(tvl_r.extracted_metrics["net_deduplicated_tvl_usd"]) > 1_000_000_000

    # Verify real paywall cliff (/emissions returns 402 on free keyless tier)
    em_resp = await safe_http_get("https://api.llama.fi/emissions", allow_hosts={"api.llama.fi"})
    assert em_resp.status_code in {402, 403, 404}


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_hyperliquid_l2book_and_polymarket_gamma() -> None:
    """Live Hyperliquid HYPE L2 exit liquidity + Polymarket keyless Gamma read + Gate D2 lint."""
    reg = load_registry(Path("crux-vault"))
    liq_rcpt, _ = await run_exit_liquidity_audit(reg["hyperliquid"])
    assert liq_rcpt.status == EvidenceStatus.VERIFIED, f"HL L2 failed: {liq_rcpt.failure_reason}"
    assert float(liq_rcpt.extracted_metrics["cex_depth_plus_minus_2pct_usd"]) > 0

    # Confirm Gate D2 passes live receipt-backed markdown
    md = (
        f"- Hyperliquid HYPE +-2% depth verified at ${liq_rcpt.extracted_metrics['cex_depth_plus_minus_2pct_usd']} "
        f"[{liq_rcpt.receipt_id}].\n"
    )
    lint = lint_markdown_output(md, {liq_rcpt.receipt_id: liq_rcpt})
    assert lint.passed is True, f"Gate D2 failed unexpectedly: {lint.violations}"

    pm_resp = await safe_http_get(
        "https://gamma-api.polymarket.com/markets?limit=1&active=true",
        allow_hosts={"gamma-api.polymarket.com"},
    )
    assert pm_resp.status_code == 200
    assert isinstance(pm_resp.json(), list) and len(pm_resp.json()) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_configured_keys_helius_etherscan_safe_hypersync() -> None:
    """Verify configured live API keys (Helius, Etherscan v2, Safe API, Envio HyperSync) without leaking secrets."""
    load_local_env()
    reg = load_registry(Path("crux-vault"))

    # 1. Helius Solana RPC (if configured, ensure it actually routed through Helius & never leaked key in source_id)
    sol_r, _ = await run_solana_mint_authority_audit(reg["pyusd-solana"])
    assert sol_r.status == EvidenceStatus.VERIFIED
    if "helius" in os.getenv("HELIUS_SOLANA_RPC_URL", ""):
        assert "helius" in sol_r.source_id
        assert "api-key" not in sol_r.source_id

    # 2. Etherscan API v2 (on USDC implementation)
    if os.getenv("ETHERSCAN_API_KEY"):
        evm_r, _ = await run_evm_proxy_admin_audit(reg["usdc-ethereum"])
        assert evm_r.status == EvidenceStatus.VERIFIED
        assert evm_r.extracted_metrics.get("etherscan_v2_verified") == "true"

    # 3. Safe Transaction Service API (pass lowercase address to prove automatic EIP-55 checksumming works live!)
    if os.getenv("SAFE_API_KEY"):
        safe_info = await _check_safe_multisig("eth", "0x849d52316331967b6ff1198e5e32a0eb168d039d")
        assert safe_info is not None and safe_info["threshold"] >= 1 and safe_info["owners_count"] >= 1

    # 4. GitHub authenticated rate limit (5,000 req/hr when GITHUB_TOKEN is set)
    if gh_tok := os.getenv("GITHUB_TOKEN"):
        gh_resp = await safe_http_get(
            "https://api.github.com/rate_limit",
            allow_hosts={"api.github.com"},
            headers={"Authorization": f"Bearer {gh_tok}"},
        )
        assert gh_resp.status_code == 200
        assert int(gh_resp.json()["rate"]["limit"]) >= 5000


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_phase3_polymarket_kalshi_deribit_baselines() -> None:
    """CRUX-19 & Gate V7.2: Live keyless probability anchors from Polymarket, Kalshi, and Deribit BTC options."""
    pm = await fetch_polymarket_baseline(query="bitcoin")
    assert pm is not None and Decimal("0.01") <= pm.p_baseline <= Decimal("0.99")
    assert pm.receipt.status == EvidenceStatus.VERIFIED

    der = await fetch_deribit_implied_prob(currency="BTC", target_multiplier=1.10, horizon_days=30)
    assert der is not None and Decimal("0.01") <= der.p_baseline <= Decimal("0.99")
    assert float(der.receipt.extracted_metrics["spot_usd"]) > 10_000

    # Kalshi public markets (verify live response or clean None if geo/rate-limited)
    kal = await fetch_kalshi_baseline()
    if kal is not None:
        assert Decimal("0.01") <= kal.p_baseline <= Decimal("0.99")


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_upgraded_verifiers_dex_quotes_bpf_v3_governance_and_q1_narratives() -> None:
    """Gate V7.2: Real external proofs for Solana BPF v3, KyberSwap/Jupiter DEX quotes, Snapshot Nakamoto & Discourse."""
    reg = load_registry(Path("crux-vault"))

    # 1. EVM upgraded fields (onchain_codehash + replay_command + source check)
    evm_r, _ = await run_evm_proxy_admin_audit(reg["aave"])
    assert evm_r.status == EvidenceStatus.VERIFIED
    assert evm_r.extracted_metrics.get("onchain_codehash", "").startswith("0x")
    assert evm_r.replay_command and evm_r.replay_command.startswith("cast storage")

    # 2. Solana BPF Loader v3 upgrade authority on Jupiter
    sol_r, _ = await run_solana_mint_authority_audit(reg["jupiter"])
    assert sol_r.status == EvidenceStatus.VERIFIED
    assert sol_r.extracted_metrics.get("program_upgrade_authority_active") == "true"
    assert len(sol_r.extracted_metrics.get("program_upgrade_authority", "")) >= 32

    # 3. Protocol economics live dailyRevenue + coins.llama.fi on-chain FDV on Aave
    econ_r, _ = await run_protocol_economics_audit(reg["aave"])
    assert len(econ_r) == 2
    assert float(econ_r[0].extracted_metrics.get("fdv_usd", "0")) > 100_000_000
    assert "revenue_30d_usd" in econ_r[1].extracted_metrics
    assert "revenue_to_fees_pct" in econ_r[1].extracted_metrics

    # 4. Exit liquidity live KyberSwap EVM DEX quote + DexScreener wash check + Hyperliquid funding/OI
    liq_r, _ = await run_exit_liquidity_audit(reg["aave"], include_dex_quotes=True)
    assert liq_r.status == EvidenceStatus.VERIFIED
    assert "dex_sell_impact_50k_bps" in liq_r.extracted_metrics
    assert "dex_vol_to_liquidity_ratio" in liq_r.extracted_metrics
    assert "hl_funding_8h_bps" in liq_r.extracted_metrics

    # 5. Governance live Snapshot voter concentration + Discourse .json + Q1 quarantined narratives
    gov_r, _ = await run_github_governance_audit(reg["aave"])
    snap_r = next((r for r in gov_r if r.source_id.startswith("snapshot_graphql:")), None)
    assert snap_r is not None and snap_r.status == EvidenceStatus.VERIFIED
    assert "discourse_recent_topics" in snap_r.extracted_metrics
    assert int(snap_r.extracted_metrics.get("recent_proposals_checked", "0")) >= 1
    assert "snapshot_top3_voter_pct" in snap_r.extracted_metrics
    assert "snapshot_nakamoto_coeff" in snap_r.extracted_metrics

    narratives = await collect_quarantined_narratives(reg["aave"])
    assert len(narratives) >= 1
    assert all(n.trust_label == "UNTRUSTED_NARRATIVE" for n in narratives)


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_all_oracle_resolvers_no_stubs() -> None:
    """Gate V4.2 & V7.2: Live verification of RelativeReturn, ProtocolNetRevenue, Snapshot Governance, and Kalshi resolvers."""
    vault = Path("crux-vault")

    # 1. RelativeReturnOracle via live Binance 30d daily candles
    rel_tmpl = RelativeReturnOracle(asset_symbol="ETH/USDT", benchmark_symbol="BTC/USDT", operator=">=", excess_return_bps="-5000")
    rel_obs, rel_rcpt, _ = await _fetch_live_observation(rel_tmpl, protocol_slug="aave", vault_dir=vault)
    assert rel_obs is not None and rel_rcpt is not None and rel_rcpt.status == EvidenceStatus.VERIFIED
    assert evaluate_oracle_template(rel_tmpl, rel_obs) in (0, 1)

    # 2. ProtocolNetRevenueOracle via live DefiLlama dailyRevenue / dailyFees (zero hardcoded '1'!)
    rev_tmpl = ProtocolNetRevenueOracle(defillama_slug="aave", window_days=30, operator=">=", threshold_ratio="0.05")
    rev_obs, rev_rcpt, _ = await _fetch_live_observation(rev_tmpl, protocol_slug="aave", vault_dir=vault)
    assert rev_obs is not None and "revenue_usd" in rev_obs and "incentives_or_unlocks_usd" not in rev_obs
    assert rev_rcpt is not None and rev_rcpt.status == EvidenceStatus.VERIFIED
    assert evaluate_oracle_template(rev_tmpl, rev_obs) in (0, 1)

    # 3. PredictionMarketOracle (Kalshi settled market live resolution)
    k_list = await safe_http_get(
        "https://api.elections.kalshi.com/trade-api/v2/markets?status=settled&limit=5",
        allow_hosts={"api.elections.kalshi.com"},
    )
    assert k_list.status_code == 200, f"Kalshi list HTTP {k_list.status_code}"
    mkts = [
        m
        for m in (k_list.json().get("markets") or [])
        if str(m.get("result", "")).lower() in {"yes", "no"}
        and str(m.get("status", "")).lower() in {"settled", "finalized", "determined"}
    ]
    assert len(mkts) >= 1, "Expected at least one settled Kalshi market with yes/no result"
    k_tmpl = PredictionMarketOracle(venue="kalshi", market_id=mkts[0]["ticker"], expected_outcome="YES")
    k_obs, k_rcpt, k_note = await _fetch_live_observation(k_tmpl, protocol_slug="aave", vault_dir=vault)
    assert k_obs is not None and k_rcpt is not None and k_rcpt.status == EvidenceStatus.VERIFIED, f"Kalshi failed: {k_note}"
    assert evaluate_oracle_template(k_tmpl, k_obs) in (0, 1)

    # 4. GovernanceProposalOracle (Snapshot closed proposal live resolution on aavedao.eth)
    from crux.security.ssrf import safe_http_post

    p_resp = await safe_http_post(
        "https://hub.snapshot.org/graphql",
        allow_hosts={"hub.snapshot.org"},
        json_body={
            "query": 'query { proposals(first: 1, where: {space: "aavedao.eth", state: "closed"}, orderBy: "created", orderDirection: desc) { id } }'
        },
    )
    assert p_resp.status_code == 200
    props = (p_resp.json().get("data") or {}).get("proposals") or []
    assert len(props) >= 1, "Expected at least one closed proposal in aavedao.eth"
    g_tmpl = GovernanceProposalOracle(
        platform="snapshot",
        space_or_governor="aavedao.eth",
        proposal_id=props[0]["id"],
        expected_state="PASSED",
    )
    g_obs, g_rcpt, _ = await _fetch_live_observation(g_tmpl, protocol_slug="aave", vault_dir=vault)
    assert g_obs is not None and g_rcpt is not None and g_rcpt.status == EvidenceStatus.VERIFIED
    assert evaluate_oracle_template(g_tmpl, g_obs) in (0, 1)


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_opportunities_engine_universe_core_trio_and_shadow_cex_flows(tmp_path: Path) -> None:
    """Gate V7.2 (ZERO MOCKS): Live $0 Opportunities scan across Hyperliquid, DefiLlama, Snapshot & HyperSync."""
    from crux.opportunities.cex_flows import fetch_evm_24h_cex_flows
    from crux.opportunities.scorer import run_opportunity_scan
    from crux.opportunities.universe import (
        fetch_defillama_fee_universe,
        fetch_hyperliquid_perp_universe,
    )

    # 1. Live bulk universes
    all_hl, liq_hl, btc_px, _ = await fetch_hyperliquid_perp_universe()
    assert len(all_hl) >= 100
    assert len(liq_hl) >= 15
    assert btc_px is not None and btc_px > Decimal("10000")

    all_llama, liq_llama, _ = await fetch_defillama_fee_universe()
    assert len(all_llama) >= 500
    assert len(liq_llama) >= 20

    # 2. Full live scan (deterministic Blind Bear + auto-lock into temp ledger/db)
    scan_res = await run_opportunity_scan(
        vault_dir=Path("crux-vault"),
        ledger_path=tmp_path / "ledger.jsonl",
        db_path=tmp_path / "crux.db",
        use_llm_bear=False,
        notify=False,
        use_whale_cache=False,
        include_cex_flows=False,
    )
    assert scan_res.btc_benchmark_price_usd is not None
    assert scan_res.engine_meta["hl_universe_total"] >= 100
    assert len(scan_res.setups) >= 1

    # 3. Live shadow CEX flows probe via Envio HyperSync on Ethereum USDC/AAVE
    reg = load_registry(Path("crux-vault"))
    summary, rcpt = await fetch_evm_24h_cex_flows(entry=reg["aave"], vault_dir=Path("crux-vault"))
    if rcpt is not None:
        assert rcpt.status == EvidenceStatus.VERIFIED
        assert summary is not None


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_trader_upgrades_charts_unlocks_and_solana_cex_flows() -> None:
    """Gate V7.2 (ZERO MOCKS): Live Hyperliquid OHLCV candles, DefiLlama unlock cliffs & Solana Helius CEX flows."""
    from crux.opportunities.cex_flows import evaluate_cex_flow_confirmation
    from crux.opportunities.charts import fetch_asset_mini_chart, fetch_live_hl_mark_prices
    from crux.opportunities.unlocks import fetch_unlock_cliff_for_asset
    from crux.schemas.opportunity import SetupDirection

    # 1. Live Hyperliquid 48h OHLCV candles & live mark prices
    chart = await fetch_asset_mini_chart(symbol="HYPE", hours=48, interval="1h", use_cache=False)
    assert chart["source"] == "hyperliquid"
    assert len(chart["candles"]) >= 24
    assert Decimal(chart["latest_price"]) > Decimal("0")

    mids = await fetch_live_hl_mark_prices(use_cache=False)
    assert "BTC" in mids and mids["BTC"] > Decimal("10000")

    # 2. Live DefiLlama emissions unlock cliff schedule for Arbitrum
    reg = load_registry(Path("crux-vault"))
    u_sum, u_rcpt = await fetch_unlock_cliff_for_asset(
        asset_symbol="ARB",
        entry=reg["arbitrum"],
        reference_price_usd=Decimal("0.50"),
    )
    assert u_sum is not None and u_rcpt is not None
    assert u_rcpt.status == EvidenceStatus.VERIFIED
    assert u_rcpt.source_id == "defillama_emissions:arbitrum"

    # 3. Live Solana SPL CEX flow evaluation on Jupiter (Helius 24h CEX ATAs when key present, else largest-accounts fallback)
    load_local_env()
    ev = await evaluate_cex_flow_confirmation(
        entry=reg["jupiter"],
        direction=SetupDirection.LONG,
        reference_price_usd=Decimal("0.50"),
        vault_dir=Path("crux-vault"),
    )
    assert ev.receipt is not None and ev.receipt.status == EvidenceStatus.VERIFIED
    assert ev.note is not None
