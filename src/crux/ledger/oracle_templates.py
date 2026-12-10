"""Deterministic evaluator for all 6 pinned typed JSON oracle templates (Gate V4.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..schemas.forecast import (
    ContractControlPlaneOracle,
    GovernanceProposalOracle,
    OnchainSupplyFlowOracle,
    OracleTemplate,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
    RelativeReturnOracle,
)


def _compare(lhs: Decimal, op: str, rhs: Decimal) -> bool:
    if op == ">=":
        return lhs >= rhs
    if op == "<=":
        return lhs <= rhs
    if op == ">":
        return lhs > rhs
    if op == "<":
        return lhs < rhs
    raise ValueError(f"Unsupported operator: {op}")


def evaluate_oracle_template(template: OracleTemplate, observed: dict[str, Any]) -> int:
    """Evaluate a pinned typed JSON oracle template strictly to unconditional binary `{0, 1}`."""
    if isinstance(template, RelativeReturnOracle):
        asset_ret = Decimal(str(observed["asset_return_bps"]))
        bench_ret = Decimal(str(observed["benchmark_return_bps"]))
        excess = asset_ret - bench_ret
        return 1 if _compare(excess, template.operator, Decimal(template.excess_return_bps)) else 0

    if isinstance(template, ProtocolNetRevenueOracle):
        # Supports either (revenue_usd / fees_usd) protocol capture ratio OR (fees_usd / incentives_or_unlocks_usd)
        if "incentives_or_unlocks_usd" in observed and observed["incentives_or_unlocks_usd"] is not None:
            num = Decimal(str(observed["fees_usd"]))
            den = Decimal(str(observed["incentives_or_unlocks_usd"]))
            if den <= 0:
                raise ValueError("Denominator incentives_or_unlocks_usd must be > 0")
            ratio = num / den
        elif "revenue_usd" in observed and "fees_usd" in observed:
            num = Decimal(str(observed["revenue_usd"]))
            den = Decimal(str(observed["fees_usd"]))
            if den <= 0:
                raise ValueError("Denominator fees_usd must be > 0")
            ratio = num / den
        else:
            raise KeyError("Observed dict must contain ('fees_usd', 'incentives_or_unlocks_usd') or ('revenue_usd', 'fees_usd')")
        return 1 if _compare(ratio, template.operator, Decimal(template.threshold_ratio)) else 0

    if isinstance(template, OnchainSupplyFlowOracle):
        outflow = Decimal(str(observed["net_outflow_tokens"]))
        return 1 if _compare(outflow, template.operator, Decimal(template.threshold_tokens)) else 0

    if isinstance(template, GovernanceProposalOracle):
        return 1 if str(observed["proposal_state"]).upper() == template.expected_state else 0

    if isinstance(template, ContractControlPlaneOracle):
        inv = template.invariant
        if inv == "implementation_unchanged":
            if not template.baseline_value:
                raise ValueError("ContractControlPlaneOracle(implementation_unchanged) requires baseline_value")
            obs_impl = str(observed.get("eip1967_implementation") or "")
            if not obs_impl:
                raise ValueError("Observed dict missing non-empty eip1967_implementation")
            return 1 if obs_impl.lower() == template.baseline_value.lower() else 0
        if inv == "safe_threshold_gte_3":
            return 1 if int(observed["safe_threshold"]) >= 3 else 0
        if inv == "timelock_delay_gte_48h":
            return 1 if int(observed["timelock_delay_sec"]) >= 172800 else 0
        if inv == "solana_mint_authority_revoked":
            return 1 if observed.get("mint_authority") is None else 0
        if inv == "solana_freeze_authority_revoked":
            return 1 if observed.get("freeze_authority") is None else 0
        raise ValueError(f"Unknown control-plane invariant: {inv}")

    if isinstance(template, PredictionMarketOracle):
        return 1 if str(observed["resolved_outcome"]).upper() == template.expected_outcome else 0

    raise TypeError(f"Unsupported oracle template: {type(template)}")
