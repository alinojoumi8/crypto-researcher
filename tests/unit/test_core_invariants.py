"""Unit tests covering Gates V1.1-V1.3, V2.1, V2.3, V3.1, V3.3, V4.1-V4.3, V6.1."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crux.gates.citation_linter import lint_markdown_output
from crux.ledger.oracle_templates import evaluate_oracle_template
from crux.ledger.scoring import ResolvedForecast, compute_calibration_report
from crux.ledger.store import HashChainLedger, LedgerTamperError
from crux.proxy.app import app as proxy_app
from crux.registry import load_registry
from crux.schemas.forecast import (
    AuditProvenance,
    ContractControlPlaneOracle,
    CruxForecastContract,
    FalsifiablePrediction,
    GovernanceProposalOracle,
    OnchainSupplyFlowOracle,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
    RelativeReturnOracle,
    ResearchClassification,
)
from crux.schemas.identity import CanonicalAsset, build_tradoor_deep_link
from crux.schemas.receipts import EvidenceReceipt, EvidenceStatus
from crux.security.doom_loop import DoomLoopBreaker, DoomLoopExceededError
from crux.security.prior_masker import mask_user_query
from crux.security.ssrf import ProxySecurityError, validate_public_https_url
from crux.verifiers.decimals import assert_supply_bounds, compute_usd_value, scale_token_amount
from crux.verifiers.exit_liquidity_audit import (
    compute_plus_minus_2pct_depth,
    simulate_orderbook_sell_impact_bps,
)
from crux.verifiers.protocol_economics_audit import deduplicate_tvl_breakdown


def test_registry_loads_15_canonical_protocols() -> None:
    reg = load_registry(Path("crux-vault"))
    assert len(reg) == 15
    assert "aave" in reg and "pyusd-solana" in reg and "mantra-om" in reg
    for slug, entry in reg.items():
        asset = entry.to_canonical_asset()
        assert asset.protocol_slug == slug
        assert asset.tradoor_deep_link and asset.tradoor_deep_link.startswith("https://tradoorterminal.com/?")


def test_decimals_6_8_9_18_exact_math() -> None:
    """Gate V2.1: Exact Decimal scaling for USDC(6), WBTC(8), SOL(9), ETH(18)."""
    assert scale_token_amount(1_500_000, 6) == Decimal("1.5")
    assert scale_token_amount(25_000_000, 8) == Decimal("0.25")
    assert scale_token_amount(1_234_567_890, 9) == Decimal("1.23456789")
    assert scale_token_amount(10**18 + 5 * 10**17, 18) == Decimal("1.5")
    assert compute_usd_value(2_500_000, 6, "1.00") == Decimal("2.50")
    assert_supply_bounds(circulating=Decimal("500"), total=Decimal("1000"))
    with pytest.raises(AssertionError):
        assert_supply_bounds(circulating=Decimal("1001"), total=Decimal("1000"))


def test_lst_lrt_tvl_deduplication_and_elr_slippage() -> None:
    """Gate V2.3: Separate gross vs. double-counted TVL & compute exact orderbook ELR."""
    gross, net, excluded = deduplicate_tvl_breakdown(
        {"Ethereum": 1_000_000, "Arbitrum": 500_000, "borrowed": 400_000, "Ethereum-staking": 200_000, "doublecounted": 300_000}
    )
    assert gross == Decimal("2400000.00")
    assert net == Decimal("1500000.00")
    assert excluded == Decimal("900000.00")

    bids = [(Decimal("100"), Decimal("500")), (Decimal("99"), Decimal("1000")), (Decimal("95"), Decimal("5000"))]
    asks = [(Decimal("100.2"), Decimal("500")), (Decimal("101"), Decimal("1000"))]
    mid = (bids[0][0] + asks[0][0]) / Decimal("2")
    depth = compute_plus_minus_2pct_depth(bids, asks, mid_price=mid)
    assert depth > Decimal("200000")
    imp_50k, filled_50k = simulate_orderbook_sell_impact_bps(bids, mid_price=mid, sell_usd=Decimal("50000"))
    assert imp_50k is not None and imp_50k < Decimal("20")
    assert filled_50k > Decimal("49000")


def _make_receipt(rid: str, metrics: dict[str, str], *, status: EvidenceStatus = EvidenceStatus.VERIFIED, age_sec: int = 0) -> EvidenceReceipt:
    return EvidenceReceipt(
        receipt_id=rid,
        canonical_asset=CanonicalAsset(
            protocol_slug="aave",
            chain_id="eip155:1",
            token_address="0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
            decimals=18,
            tradoor_deep_link=build_tradoor_deep_link("binance-perp:AAVEUSDT"),
        ),
        verifier_name="test_verifier.py",
        script_sha256="a" * 64,
        source_id="test_source",
        block_or_bar_ts="21318492",
        observed_at_utc=datetime.now(timezone.utc) - timedelta(seconds=age_sec),
        freshness_ttl_sec=600,
        status=status,
        failure_reason="HTTP 402 Payment Required" if status == EvidenceStatus.UNVERIFIED else None,
        raw_payload_sha256="b" * 64,
        extracted_metrics=metrics,
    )


def test_universal_gate_d_linter_blocks_hallucinations_drift_stale_and_unverified() -> None:
    """Gates V1.1 & V1.3: Fail-closed verification on both FastPath and DeepPath prose."""
    r_ok = _make_receipt("E-111111111111", {"net_tvl_usd": "1500000.00", "slippage_bps": "18.4"})
    r_stale = _make_receipt("E-222222222222", {"fees_usd": "500000.00"}, age_sec=7200)
    r_unv = _make_receipt("E-333333333333", {}, status=EvidenceStatus.UNVERIFIED)
    store = {r.receipt_id: r for r in (r_ok, r_stale, r_unv)}

    good = (
        "- Net TVL verified at $1,500,000.00 with 18.4 bps slippage [E-111111111111].\n"
        "- Emissions feed status: [UNVERIFIED] due to HTTP 402 [E-333333333333].\n"
    )
    assert lint_markdown_output(good, store).passed is True

    # Uncited dollar figure -> FAIL
    bad_uncited = "- Protocol TVL reached $9,999,999 without any citation.\n"
    res_uncited = lint_markdown_output(bad_uncited, store)
    assert not res_uncited.passed and any(v.code == "UNCITED_METRIC" for v in res_uncited.violations)

    # Numeric drift >0.5% -> FAIL
    bad_drift = "- Net TVL verified at $1,650,000.00 [E-111111111111].\n"
    res_drift = lint_markdown_output(bad_drift, store)
    assert not res_drift.passed and any(v.code == "METRIC_DRIFT" for v in res_drift.violations)

    # Stale receipt -> FAIL
    bad_stale = "- Fees verified at $500,000.00 [E-222222222222].\n"
    res_stale = lint_markdown_output(bad_stale, store)
    assert not res_stale.passed and any(v.code == "STALE_RECEIPT" for v in res_stale.violations)

    # UNVERIFIED receipt cited without verbatim [UNVERIFIED] -> FAIL
    bad_unv = "- Emissions checked cleanly [E-333333333333].\n"
    res_unv = lint_markdown_output(bad_unv, store)
    assert not res_unv.passed and any(v.code == "MISSING_UNVERIFIED_TAG" for v in res_unv.violations)


def test_all_6_typed_oracle_templates_and_unconditional_brier_ledger(tmp_path: Path) -> None:
    """Gates V4.2 & V4.3: 6 typed JSON oracle templates, unconditional scoring, hash-chain tamper guard."""
    assert evaluate_oracle_template(
        RelativeReturnOracle(asset_symbol="AAVE/USDT", operator=">=", excess_return_bps="500"),
        {"asset_return_bps": "1200", "benchmark_return_bps": "400"},
    ) == 1
    assert evaluate_oracle_template(
        ProtocolNetRevenueOracle(defillama_slug="aave", operator=">=", threshold_ratio="1.0"),
        {"fees_usd": "800000", "incentives_or_unlocks_usd": "1000000"},
    ) == 0
    assert evaluate_oracle_template(
        OnchainSupplyFlowOracle(chain_id="eip155:1", watched_address="0x" + "1" * 40, operator=">", threshold_tokens="1000"),
        {"net_outflow_tokens": "2500.5"},
    ) == 1
    assert evaluate_oracle_template(
        GovernanceProposalOracle(platform="snapshot", space_or_governor="aave.eth", proposal_id="0xabc", expected_state="PASSED"),
        {"proposal_state": "passed"},
    ) == 1
    assert evaluate_oracle_template(
        ContractControlPlaneOracle(
            chain_id="solana:mainnet-beta",
            contract_address="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
            invariant="solana_mint_authority_revoked",
        ),
        {"mint_authority": None},
    ) == 1
    assert evaluate_oracle_template(
        PredictionMarketOracle(venue="polymarket", market_id="mkt-1", expected_outcome="YES"),
        {"resolved_outcome": "YES"},
    ) == 1

    # Hash-chain ledger commit + tamper detection
    ledger_file = tmp_path / "ledger.jsonl"
    ledger = HashChainLedger(ledger_file)
    contract = CruxForecastContract(
        contract_id="CRUX-2026-12-0001",
        canonical_asset=CanonicalAsset(
            protocol_slug="aave",
            chain_id="eip155:1",
            token_address="0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
        ),
        playbook_git_sha="forensic-base@v1",
        research_classification=ResearchClassification.CRUX_EVENT_FORECAST,
        consensus_verified_facts=["Verified receipt [E-111111111111]."],
        falsifiable_predictions=[
            FalsifiablePrediction(
                pred_id="P1",
                question="Will Aave fees exceed incentives over 30d?",
                p_model=Decimal("0.75"),
                p_baseline=Decimal("0.50"),
                baseline_source="base_rate",
                resolve_at_utc=datetime.now(timezone.utc) + timedelta(days=30),
                oracle_template=ProtocolNetRevenueOracle(defillama_slug="aave", operator=">=", threshold_ratio="1.0"),
            )
        ],
        audit_provenance=AuditProvenance(
            prompt_sha256="c" * 64,
            models_used={"deterministic": "v1"},
            evidence_receipts=["E-111111111111"],
        ),
    )
    ledger.commit_contract(contract)
    ledger.commit_resolution(contract_id="CRUX-2026-12-0001", pred_id="P1", outcome=1, evidence_receipt_id="E-111111111111")
    assert ledger.verify_chain() == 2

    # Tamper with committed probability retroactively -> MUST raise LedgerTamperError
    tampered = ledger_file.read_text(encoding="utf-8").replace("0.75", "0.95")
    ledger_file.write_text(tampered, encoding="utf-8")
    with pytest.raises(LedgerTamperError):
        ledger.verify_chain()

    # Calibration report math
    rep = compute_calibration_report(
        [
            ResolvedForecast("C1", "P1", "aave", Decimal("0.80"), Decimal("0.50"), 1),
            ResolvedForecast("C2", "P1", "jupiter", Decimal("0.20"), Decimal("0.50"), 0),
        ]
    )
    assert rep.brier_model == Decimal("0.0400")
    assert rep.brier_baseline == Decimal("0.2500")
    assert rep.brier_skill_score == Decimal("0.8400")
    assert rep.kish_n_eff == Decimal("2.00")


def test_security_ssrf_doom_loop_prior_masker_and_proxy_write_block() -> None:
    """Gates V3.1, V3.3, V4.1, V6.1."""
    # SSRF / non-HTTPS / unlisted host rejection
    for bad_url in (
        "http://api.llama.fi/protocols",
        "https://169.254.169.254/latest/meta-data/",
        "https://127.0.0.1:8787/health",
        "https://evil-attacker.example/steal",
    ):
        with pytest.raises(ProxySecurityError):
            validate_public_https_url(bad_url, allow_hosts={"api.llama.fi"}, resolve_dns=False)

    # Proxy blocks signing/write RPC methods (V3.1)
    client = TestClient(proxy_app)
    resp = client.post(
        "/deterministic/rpc",
        json={"chain_id": "eip155:1", "method": "eth_sendRawTransaction", "params": ["0xdeadbeef"]},
    )
    assert resp.status_code == 403

    # User-Prior Masker strips directional bias (V4.1)
    asset = CanonicalAsset(protocol_slug="aave", chain_id="eip155:1", token_address="0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9")
    masked = mask_user_query(protocol_slug="aave", canonical_asset=asset, raw_user_prompt="I hold a huge bag, prove Aave is a safe 10x moonshot!")
    assert masked.bias_stripped is True
    assert "10x" not in masked.neutral_research_question
    assert "bag" not in masked.neutral_research_question

    # Doom-loop 3-repeat breaker (V6.1)
    breaker = DoomLoopBreaker(max_steps=10, max_repeats=3)
    breaker.record_call("get_tvl", {"slug": "aave"})
    breaker.record_call("get_tvl", {"slug": "aave"})
    with pytest.raises(DoomLoopExceededError):
        breaker.record_call("get_tvl", {"slug": "aave"})
