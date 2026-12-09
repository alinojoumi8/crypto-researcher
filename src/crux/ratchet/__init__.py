"""Phase 3 Epistemic Ratchet, Real-Money Baselines, DuckDB Contagion Graph, and Mechanism Simulator."""

from .baselines import (
    MarketBaselineAnchor,
    black_scholes_prob_above_strike,
    fetch_deribit_implied_prob,
    fetch_kalshi_baseline,
    fetch_polymarket_baseline,
)
from .contagion_graph import ContagionEdge, ContagionGraph, ContagionHit
from .shadow_runner import (
    LookaheadLeakageError,
    ShadowCandidate,
    ShadowRatchetStore,
    draft_meta_postmortem_pr,
)
from .simulator import StressScenarioResult, run_mechanism_stress_simulation
from .stats_gate import (
    FactorBetaAudit,
    PromotionDecision,
    compute_deflated_sharpe_prob,
    evaluate_candidate_promotion,
    run_factor_beta_ablation,
)

__all__ = [
    "ContagionEdge",
    "ContagionGraph",
    "ContagionHit",
    "FactorBetaAudit",
    "LookaheadLeakageError",
    "MarketBaselineAnchor",
    "PromotionDecision",
    "ShadowCandidate",
    "ShadowRatchetStore",
    "StressScenarioResult",
    "black_scholes_prob_above_strike",
    "compute_deflated_sharpe_prob",
    "draft_meta_postmortem_pr",
    "evaluate_candidate_promotion",
    "fetch_deribit_implied_prob",
    "fetch_kalshi_baseline",
    "fetch_polymarket_baseline",
    "run_factor_beta_ablation",
    "run_mechanism_stress_simulation",
]
