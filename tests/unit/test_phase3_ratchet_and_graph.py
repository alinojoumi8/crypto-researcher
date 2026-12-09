"""Phase 3 Unit & Anti-Leakage Tests (CRUX-19 through CRUX-24, Gates V5.1, V5.2, V5.3)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from crux.ledger.scoring import ResolvedForecast
from crux.ratchet.baselines import black_scholes_prob_above_strike
from crux.ratchet.contagion_graph import ContagionGraph
from crux.ratchet.shadow_runner import (
    LookaheadLeakageError,
    ShadowRatchetStore,
    draft_meta_postmortem_pr,
)
from crux.ratchet.simulator import run_mechanism_stress_simulation
from crux.ratchet.stats_gate import (
    compute_deflated_sharpe_prob,
    evaluate_candidate_promotion,
    run_factor_beta_ablation,
)
from crux.registry import load_registry
from crux.schemas.receipts import EvidenceReceipt, EvidenceStatus


def test_black_scholes_options_implied_probability() -> None:
    """CRUX-19: Exact risk-neutral N(d2) monotonic across strikes."""
    p_atm = black_scholes_prob_above_strike(spot=100_000, strike=100_000, iv_annual=0.60, days_to_expiry=30)
    p_otm = black_scholes_prob_above_strike(spot=100_000, strike=120_000, iv_annual=0.60, days_to_expiry=30)
    p_itm = black_scholes_prob_above_strike(spot=100_000, strike=80_000, iv_annual=0.60, days_to_expiry=30)
    assert Decimal("0.01") < p_otm < p_atm < p_itm < Decimal("0.99")


def test_shadow_ratchet_physically_blocks_historical_back_replay(tmp_path: Path) -> None:
    """CRUX-21 & Gate V5.1: Any observation preceding candidate.created_at_utc MUST raise LookaheadLeakageError."""
    store = ShadowRatchetStore(tmp_path / "shadow.db")
    created_ts = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
    cand = store.register_candidate(
        candidate_id="cand-v2-test",
        parent_playbook="forensic-base.md",
        candidate_path=tmp_path / "cand.md",
        created_at_utc=created_ts,
    )
    assert cand.trial_number == 1 and store.get_cumulative_n_trials() == 1

    # Historical replay (1 second before creation) -> HARD BLOCKED
    with pytest.raises(LookaheadLeakageError, match="HISTORICAL BACK-REPLAY"):
        store.record_prospective_observation(
            obs_id="OBS-past",
            candidate_id="cand-v2-test",
            protocol_slug="aave",
            observed_at_utc=created_ts - timedelta(seconds=1),
            p_champion=Decimal("0.60"),
            p_challenger=Decimal("0.75"),
            p_baseline=Decimal("0.50"),
            outcome=1,
        )

    # Prospective future observation -> ACCEPTED
    obs = store.record_prospective_observation(
        obs_id="OBS-future",
        candidate_id="cand-v2-test",
        protocol_slug="aave",
        observed_at_utc=created_ts + timedelta(hours=1),
        p_champion=Decimal("0.60"),
        p_challenger=Decimal("0.75"),
        p_baseline=Decimal("0.50"),
        outcome=1,
    )
    assert obs.outcome == 1


def test_meta_postmortem_pr_and_multiple_testing_dsr_promotion_gate(tmp_path: Path) -> None:
    """CRUX-20 & CRUX-22 (Gates V5.2, V5.3): Enforces N_eff >= 40, BSS > +0.08, ECE < 0.05, and DSR >= 0.95."""
    store = ShadowRatchetStore(tmp_path / "shadow.db")
    base = tmp_path / "forensic-base.md"
    base.write_text("# Base Playbook\n", encoding="utf-8")
    cand, cand_path = draft_meta_postmortem_pr(
        resolved_forecasts=[ResolvedForecast("C1", "P1", "aave", Decimal("0.90"), Decimal("0.50"), 0)],
        base_playbook_path=base,
        candidates_dir=tmp_path / "candidates",
        store=store,
    )
    assert cand_path.exists() and "HUMAN PR APPROVAL REQUIRED" in cand_path.read_text(encoding="utf-8")

    # 1. Small sample (n=10) -> BLOCKED by Kish N_eff < 40
    t0 = cand.created_at_utc + timedelta(minutes=1)
    for i in range(10):
        store.record_prospective_observation(
            obs_id=f"O-{i}",
            candidate_id=cand.candidate_id,
            protocol_slug=f"proto-{i}",
            observed_at_utc=t0 + timedelta(minutes=i),
            p_champion=Decimal("0.55") if i % 2 == 0 else Decimal("0.45"),
            p_challenger=Decimal("0.80") if i % 2 == 0 else Decimal("0.20"),
            p_baseline=Decimal("0.50"),
            outcome=1 if i % 2 == 0 else 0,
        )
    dec_small = evaluate_candidate_promotion(
        candidate_id=cand.candidate_id,
        pairs=store.get_resolved_pairs(cand.candidate_id),
        n_trials_cumulative=1,
    )
    assert not dec_small.approved_for_human_pr
    assert any("Kish N_eff" in r for r in dec_small.blocking_reasons)

    # 2. Scale to 100 independent protocols with strong calibrated challenger (85% win at 0.85) -> APPROVED!
    for i in range(10, 100):
        is_pos_bucket = i % 2 == 0
        # 3 out of 20 pairs flip (~15% miss -> empirical accuracy 0.85 matching p=0.85 -> ECE = 0.00!)
        flip = ((i // 2) % 20) in {0, 7, 14}
        outcome = (0 if flip else 1) if is_pos_bucket else (1 if flip else 0)
        p_chall = Decimal("0.85") if is_pos_bucket else Decimal("0.15")
        p_champ = Decimal("0.55") if is_pos_bucket else Decimal("0.45")
        store.record_prospective_observation(
            obs_id=f"O-{i}",
            candidate_id=cand.candidate_id,
            protocol_slug=f"proto-{i}",
            observed_at_utc=t0 + timedelta(minutes=i),
            p_champion=p_champ,
            p_challenger=p_chall,
            p_baseline=Decimal("0.50"),
            outcome=outcome,
        )
    for i in range(10):
        is_pos_bucket = i % 2 == 0
        flip = ((i // 2) % 20) in {0, 7, 14}
        outcome = (0 if flip else 1) if is_pos_bucket else (1 if flip else 0)
        store.record_prospective_observation(
            obs_id=f"O-{i}",
            candidate_id=cand.candidate_id,
            protocol_slug=f"proto-{i}",
            observed_at_utc=t0 + timedelta(minutes=i),
            p_champion=Decimal("0.55") if is_pos_bucket else Decimal("0.45"),
            p_challenger=Decimal("0.85") if is_pos_bucket else Decimal("0.15"),
            p_baseline=Decimal("0.50"),
            outcome=outcome,
        )

    pairs_100 = store.get_resolved_pairs(cand.candidate_id)
    dec_pass = evaluate_candidate_promotion(candidate_id=cand.candidate_id, pairs=pairs_100, n_trials_cumulative=2)
    assert dec_pass.approved_for_human_pr is True, f"Unexpected blocks: {dec_pass.blocking_reasons}"
    assert dec_pass.challenger_report.kish_n_eff == Decimal("100.00")
    assert dec_pass.challenger_report.brier_skill_score > Decimal("0.08")
    assert dec_pass.challenger_report.ece_10bin < Decimal("0.05")
    assert dec_pass.dsr_probability >= 0.95

    # 3. DSR penalizes high N_trials multiple-testing fishing!
    dsr_1 = compute_deflated_sharpe_prob(diffs=[0.04, 0.01, 0.03, -0.01, 0.02, 0.05, 0.01, 0.02, -0.01, 0.03], n_trials=1)
    dsr_500 = compute_deflated_sharpe_prob(diffs=[0.04, 0.01, 0.03, -0.01, 0.02, 0.05, 0.01, 0.02, -0.01, 0.03], n_trials=500)
    assert dsr_500 < dsr_1


def test_rta_bench_1_factor_beta_and_headline_ablation() -> None:
    """CRUX-22 (Gate V5.2): Rejects strategies whose returns are 95% plain BTC beta."""
    btc = [0.05, -0.04, 0.03, -0.06, 0.02, 0.04, -0.03, 0.01]
    beta_clone = [x * 1.1 for x in btc]  # pure BTC beta, zero alpha
    audit_beta = run_factor_beta_ablation(
        strategy_returns=beta_clone,
        btc_returns=btc,
        full_bss=0.12,
        headline_ablated_bss=0.10,
    )
    assert audit_beta.beta_variance_share > 0.95
    assert audit_beta.passes_alpha_check is False

    # Genuine idiosyncratic alpha orthogonal to BTC (exact cov=0, beta=0, R^2=0)
    btc_orth = [0.05, -0.05, 0.05, -0.05, 0.04, -0.04, 0.04, -0.04]
    idiosyncratic = [0.03, 0.03, 0.01, 0.01, 0.04, 0.04, 0.02, 0.02]
    audit_alpha = run_factor_beta_ablation(
        strategy_returns=idiosyncratic,
        btc_returns=btc_orth,
        full_bss=0.15,
        headline_ablated_bss=0.11,
    )
    assert audit_alpha.beta_variance_share < 0.01
    assert audit_alpha.alpha_per_period > 0 and audit_alpha.passes_alpha_check is True


def test_duckdb_contagion_blast_radius_under_2_seconds() -> None:
    """CRUX-23: Recursive DuckDB blast-radius traversal executes well under 2,000 ms."""
    g = ContagionGraph()
    hits, elapsed_ms = g.query_blast_radius("lido")
    assert elapsed_ms < 2000.0
    exposed = {h.target_protocol for h in hits}
    assert {"aave", "eigenlayer", "pendle", "curve"}.issubset(exposed)

    chokepoints = g.top_systemic_chokepoints(limit=5)
    assert len(chokepoints) >= 3
    assert chokepoints[0][1] >= 4  # Top chokepoint reaches >=4 protocols


def test_mechanism_stress_simulator_emits_calc_receipt() -> None:
    """CRUX-24: Deterministic 4-regime simulator computes exact Decimal stress regimes and CalcReceipt."""
    reg = load_registry(Path("crux-vault"))
    asset = reg["aave"].to_canonical_asset()
    rcpt = EvidenceReceipt(
        receipt_id="E-123456789abc",
        canonical_asset=asset,
        verifier_name="protocol_economics_audit.py",
        script_sha256="a" * 64,
        source_id="defillama_free:protocol",
        block_or_bar_ts="2026-12-03T12:00:00Z",
        status=EvidenceStatus.VERIFIED,
        raw_payload_sha256="b" * 64,
        extracted_metrics={
            "net_deduplicated_tvl_usd": "15000000000.00",
            "fees_30d_usd": "40000000.00",
            "cex_depth_plus_minus_2pct_usd": "500000.00",
            "sell_impact_250k_bps": "40.0",
        },
    )
    scenarios, calc_rcpt = run_mechanism_stress_simulation(
        protocol_slug="aave",
        receipts=[rcpt],
        monthly_unlock_usd="50000000",
        horizon_days=90,
    )
    assert len(scenarios) == 4
    assert calc_rcpt.assertions_passed is True
    assert calc_rcpt.calc_receipt_id.startswith("C-")
    assert scenarios[3].estimated_exit_slippage_bps > scenarios[0].estimated_exit_slippage_bps
