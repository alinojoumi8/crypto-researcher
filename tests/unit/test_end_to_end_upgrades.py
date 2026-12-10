"""Unit tests verifying all end-to-end hardening upgrades across verifiers, ledger, ratchet, and dashboard."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crux.dashboard.app import create_dashboard_app
from crux.ledger.forecast_builder import build_forecast_contract, make_deterministic_contract_id
from crux.ledger.oracle_templates import evaluate_oracle_template
from crux.ledger.resolver import classify_snapshot_outcome
from crux.ledger.scoring import ResolvedForecast, compute_calibration_report
from crux.ledger.store import HashChainLedger
from crux.llm import BudgetExceededError, chat_completion
from crux.proxy.clients.evm_rpc import (
    decode_abi_address,
    decode_abi_address_array,
    decode_abi_bool,
    decode_abi_uint256,
    decode_diamond_facet_count,
)
from crux.proxy.clients.hypersync_duckdb import aggregate_transfers_in_duckdb
from crux.ratchet.contagion_graph import ContagionGraph
from crux.ratchet.shadow_runner import ShadowRatchetStore
from crux.ratchet.stats_gate import evaluate_candidate_promotion, run_factor_beta_ablation
from crux.registry import ProtocolDependencySpec, ProtocolEntry, load_registry
from crux.schemas.forecast import ProtocolNetRevenueOracle, UnresolvedCrux
from crux.schemas.receipts import EvidenceReceipt, EvidenceStatus
from crux.storage.bitemporal import BiTemporalStore
from crux.verifiers.evm_proxy_admin_audit import detect_rebasing_or_fot_traits
from crux.verifiers.github_governance_audit import compute_voter_concentration


def test_evm_abi_decoders_and_rebasing_fot_detection() -> None:
    addr_word = "0x" + ("0" * 24) + "7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9"
    assert decode_abi_address(addr_word) == "0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9"
    assert decode_abi_uint256("0x" + hex(172800)[2:].zfill(64)) == 172800
    assert decode_abi_bool("0x" + "0" * 63 + "1") is True
    assert decode_abi_bool("0x" + "0" * 64) is False

    # ABI-encoded address[] of length 2
    arr_hex = (
        "0x"
        + hex(32)[2:].zfill(64)
        + hex(2)[2:].zfill(64)
        + ("0" * 24) + "1111111111111111111111111111111111111111"
        + ("0" * 24) + "2222222222222222222222222222222222222222"
    )
    decoded = decode_abi_address_array(arr_hex)
    assert decoded is not None and len(decoded) == 2

    # EIP-2535 facets() head layout with 3 facets
    facets_hex = "0x" + hex(32)[2:].zfill(64) + hex(3)[2:].zfill(64) + ("0" * 64) * 3
    assert decode_diamond_facet_count(facets_hex) == 3

    assert detect_rebasing_or_fot_traits("function getSharesByPooledEth(uint256) external view") == "rebasing"
    assert detect_rebasing_or_fot_traits("uint256 private _taxFee = 5;") == "fee_on_transfer"
    assert detect_rebasing_or_fot_traits("contract PlainERC20 { function transfer() external {} }") == "standard_erc20"


def test_snapshot_voter_concentration_and_duckdb_transfer_aggregation() -> None:
    votes = [{"vp": 400}, {"vp": 250}, {"vp": 100}, {"vp": 150}, {"vp": 100}]
    top3_pct, nakamoto = compute_voter_concentration(votes, 1000)
    assert top3_pct == Decimal("80.0")
    assert nakamoto == 2

    logs = [
        {
            "block_number": 21000001,
            "topics": [
                "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
                "0x" + "0" * 24 + "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "0x" + "0" * 24 + "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            ],
            "data": hex(2_500_000),  # 2.5 USDC (6 decimals)
        },
        {
            "block_number": 21000002,
            "topics": [
                "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
                "0x" + "0" * 24 + "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                "0x" + "0" * 24 + "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            ],
            "data": hex(500_000),  # 0.5 USDC back in
        },
    ]
    agg = aggregate_transfers_in_duckdb(
        logs=logs,
        decimals=6,
        watched_address="0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    )
    assert agg["transfer_log_count"] == "2"
    assert agg["watched_outflow_tokens"] == "2.5000"
    assert agg["watched_inflow_tokens"] == "0.5000"
    assert agg["watched_net_outflow_tokens"] == "2.0000"


def test_murphy_decomposition_revenue_ratio_and_ledger_mirror(tmp_path: Path) -> None:
    # 1. Revenue-to-fees ratio mode in ProtocolNetRevenueOracle
    tmpl = ProtocolNetRevenueOracle(defillama_slug="aave", window_days=30, operator=">=", threshold_ratio="0.10")
    assert evaluate_oracle_template(tmpl, {"revenue_usd": "5000000", "fees_usd": "20000000"}) == 1
    assert evaluate_oracle_template(tmpl, {"revenue_usd": "1000000", "fees_usd": "20000000"}) == 0

    # 2. Exact Murphy (1973) calibration-vs-discrimination decomposition with intra-bin p variation
    # Verifies Brier == Reliability - Resolution + Uncertainty even when 0.81 and 0.89 share the [0.8, 0.9) ECE bin!
    forecasts = [
        ResolvedForecast("C1", "P1", "aave", Decimal("0.81"), Decimal("0.50"), 0),
        ResolvedForecast("C2", "P1", "lido", Decimal("0.89"), Decimal("0.50"), 1),
        ResolvedForecast("C3", "P1", "uni", Decimal("0.15"), Decimal("0.50"), 0),
        ResolvedForecast("C4", "P1", "gmx", Decimal("0.15"), Decimal("0.50"), 0),
        ResolvedForecast("C5", "P1", "pendle", Decimal("0.85"), Decimal("0.50"), 1),
    ]
    rep = compute_calibration_report(forecasts)
    reconstructed = rep.murphy_reliability - rep.murphy_resolution + rep.murphy_uncertainty
    assert abs(rep.brier_model - reconstructed) <= Decimal("0.0002")
    assert rep.murphy_resolution > Decimal("0")

    # Verify exact 2-point intra-bin case (0.81->0, 0.89->1): Brier == 0.3341 == REL - RES + UNC
    rep2 = compute_calibration_report([forecasts[0], forecasts[1]])
    assert rep2.brier_model == Decimal("0.3341")
    assert (rep2.murphy_reliability - rep2.murphy_resolution + rep2.murphy_uncertainty) == Decimal("0.3341")

    # 3. HashChainLedger read-only mirror sync
    mirror_dir = tmp_path / "mirror"
    ledger = HashChainLedger(tmp_path / "ledger.jsonl", mirror_dir=mirror_dir)
    reg = load_registry(Path("crux-vault"))
    now = datetime.now(timezone.utc)
    rcpt = EvidenceReceipt(
        receipt_id="E-111111111111",
        canonical_asset=reg["aave"].to_canonical_asset(),
        verifier_name="evm_proxy_admin_audit.py",
        script_sha256="a" * 64,
        source_id="evm_jsonrpc:test",
        block_or_bar_ts="21000000:0xabc",
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256="b" * 64,
        extracted_metrics={"is_upgradeable_proxy": "true", "source_verified_any": "true", "eip1967_implementation": "0x" + "1" * 40},
    )
    contract = build_forecast_contract(
        entry=reg["aave"],
        receipts=[rcpt],
        discrepancies=[],
        prompt_sha256="c" * 64,
        models_used={"synthesis": "test"},
        unresolved_cruxes=[
            UnresolvedCrux(
                crux_id="CRUX-1",
                empirical_variable="Will Aave fee switch retain >10% capture?",
                bull_mechanism_cited="Treasury capture remains above 12%.",
                bear_mechanism_cited="Incentive competition compresses net margin.",
            )
        ],
        now=now,
    )
    assert len(contract.risk_watch_triggers) >= 2
    assert len(contract.unresolved_cruxes) == 1
    assert contract.contract_id == make_deterministic_contract_id("aave", now)

    ledger.commit_contract(contract)
    assert (mirror_dir / "ledger.jsonl").exists()
    assert (mirror_dir / "ledger.sha256").exists()


@pytest.mark.asyncio
async def test_daily_budget_ledger_fails_closed_when_cap_exceeded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "budget.db"
    store = BiTemporalStore(db_path)
    store.record_llm_spend(prompt_tokens=100_000, completion_tokens=50_000, estimated_cost_usd=10.50, hard_cap_usd=10.0)
    monkeypatch.setenv("CRUX_DAILY_BUDGET_USD", "10.0")
    monkeypatch.setenv("CRUX_DISABLE_BUDGET_LEDGER", "0")
    with pytest.raises(BudgetExceededError, match="Daily LLM budget cap reached"):
        await chat_completion(
            system_prompt="test",
            user_prompt="test",
            budget_db_path=db_path,
        )


    # Also verify atomic pre-dispatch budget reservation blocks concurrent over-allocation
    db_res = tmp_path / "budget_res.db"
    res_store = BiTemporalStore(db_res)
    day1, amt1 = res_store.reserve_llm_budget(projected_cost_usd=0.60, hard_cap_usd=1.00)
    with pytest.raises(PermissionError, match="Daily LLM budget cap reached"):
        res_store.reserve_llm_budget(projected_cost_usd=0.50, hard_cap_usd=1.00)
    res_store.reconcile_llm_budget(
        day_utc=day1,
        reserved_cost_usd=amt1,
        prompt_tokens=100,
        completion_tokens=50,
        actual_cost_usd=0.02,
        hard_cap_usd=1.00,
        count_call=True,
    )
    after = res_store.get_daily_budget(day_utc=day1, default_cap_usd=1.00)
    assert after["reserved_cost_usd"] == 0.0
    assert after["estimated_cost_usd"] == 0.02
    assert after["exceeded"] is False


def test_shadow_ratchet_live_auto_hook_factor_beta_gate_and_dashboard_tamper_handling(tmp_path: Path) -> None:
    # 1. Shadow auto-hook: candidate WITHOUT declared calibration rule or explicit output is NEVER synthetically scored;
    #    candidate WITH explicit candidate calibration parameter IS scored using its own rule.
    shadow = ShadowRatchetStore(tmp_path / "shadow.db")
    plain_md = tmp_path / "plain_cand.md"
    plain_md.write_text("# challenger without calibration rule", encoding="utf-8")
    cand_md = tmp_path / "cand.md"
    cand_md.write_text("# challenger\nbaseline_shrinkage_alpha: 0.25\n", encoding="utf-8")
    t0 = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
    plain_cand = shadow.register_candidate(
        candidate_id="cand-unconfigured",
        parent_playbook="forensic-base.md",
        candidate_path=plain_md,
        created_at_utc=t0,
    )
    cand = shadow.register_candidate(
        candidate_id="cand-live-1",
        parent_playbook="forensic-base.md",
        candidate_path=cand_md,
        created_at_utc=t0,
    )
    recs = shadow.record_live_shadow_forecast_for_active_candidates(
        forecast_key="CRUX-2026-12-1001:P1",
        protocol_slug="aave",
        observed_at_utc=t0 + timedelta(minutes=5),
        p_champion=Decimal("0.88"),
        p_baseline=Decimal("0.80"),
    )
    assert len(recs) == 1
    assert recs[0].candidate_id == cand.candidate_id
    assert recs[0].p_challenger == Decimal("0.8600")
    assert len(shadow.get_resolved_pairs(plain_cand.candidate_id)) == 0
    assert shadow.resolve_matching_observations(forecast_key="CRUX-2026-12-1001:P1", outcome=1) == 1
    assert len(shadow.get_resolved_pairs(cand.candidate_id)) == 1

    # 2. Factor-beta audit wired into evaluate_candidate_promotion
    bad_beta = run_factor_beta_ablation(
        strategy_returns=[0.01, -0.02, 0.03, -0.01, 0.02, -0.03],
        btc_returns=[0.01, -0.02, 0.03, -0.01, 0.02, -0.03],
        full_bss=0.12,
        headline_ablated_bss=-0.02,
    )
    dec = evaluate_candidate_promotion(
        candidate_id=cand.candidate_id,
        pairs=shadow.get_resolved_pairs(cand.candidate_id),
        n_trials_cumulative=1,
        factor_beta_audit=bad_beta,
    )
    assert dec.approved_for_human_pr is False
    assert any("Factor-beta" in r for r in dec.blocking_reasons)

    # 3. Registry dependency ingestion into DuckDB contagion graph
    entry = ProtocolEntry(
        slug="test-proto",
        name="Test Proto",
        category="lending",
        tier="custom",
        chain_id="eip155:1",
        token_address="0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
        dependencies=[
            ProtocolDependencySpec(
                source_node="oracle:custom-feed",
                dependency_type="oracle",
                exposure_weight=0.85,
                evidence_note="Registry dependency test",
            )
        ],
    )
    import yaml

    reg_vault = tmp_path / "vault"
    reg_vault.mkdir()
    (reg_vault / "registry.yaml").write_text(
        yaml.safe_dump({"schema_version": 1, "protocols": [entry.model_dump(exclude_none=True)]}),
        encoding="utf-8",
    )
    g = ContagionGraph(seed_defaults=False)
    assert g.ingest_registry_dependencies(reg_vault) == 1
    hits, _ = g.query_blast_radius("oracle:custom-feed")
    assert len(hits) == 1 and hits[0].target_protocol == "test-proto"

    # 4. Dashboard /api/ledger gracefully returns intact=False on tamper (never HTTP 500) + /api/mcp-status + evaluate
    tampered_ledger = tmp_path / "tampered.jsonl"
    tampered_ledger.write_text('{"seq":1,"prev_hash":"deadbeef","record_type":"FORECAST_COMMIT","committed_at_utc":"2026-12-10T00:00:00Z","payload":{},"entry_hash":"bad"}\n', encoding="utf-8")
    dash = create_dashboard_app(
        vault_dir=Path("crux-vault"),
        ledger_path=tampered_ledger,
        db_path=tmp_path / "dash.db",
        shadow_db_path=tmp_path / "shadow.db",
    )
    client = TestClient(dash)
    r_led = client.get("/api/ledger")
    assert r_led.status_code == 200
    assert r_led.json()["intact"] is False

    r_mcp = client.get("/api/mcp-status")
    assert r_mcp.status_code == 200
    assert r_mcp.json()["exists"] is True

    r_eval = client.post(f"/api/actions/ratchet/evaluate/{cand.candidate_id}")
    assert r_eval.status_code == 200
    assert r_eval.json()["approved_for_human_pr"] is False
    assert r_eval.json()["n_resolved"] == 1


def test_snapshot_whole_word_governance_classification() -> None:
    # "For tokenomics upgrade" contains substring "no" inside "tokenomics" — must classify PASSED!
    state, _ = classify_snapshot_outcome(
        choices=["For tokenomics upgrade", "Against"],
        scores=[950.0, 50.0],
        quorum=500.0,
    )
    assert state == "PASSED"

    # Explicit rejection wins
    state_rej, _ = classify_snapshot_outcome(
        choices=["For", "No change"],
        scores=[100.0, 900.0],
        quorum=500.0,
    )
    assert state_rej == "DEFEATED"

    # Ambiguous multi-option label fails closed (returns None instead of guessing)
    state_amb, note = classify_snapshot_outcome(
        choices=["Option A: 2% fee", "Option B: 3% fee"],
        scores=[800.0, 200.0],
        quorum=500.0,
    )
    assert state_amb is None
    assert "Ambiguous" in note
