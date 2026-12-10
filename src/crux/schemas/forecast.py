"""Regulatory-safe CruxForecastContract & 6 Pinned Typed JSON Oracle Templates (Gates V4.2, V4.3, V7.1).

CRITICAL GUARANTEES:
1. ZERO custom string expression DSL (`oracle_expr` permanently killed).
2. ZERO personalized directional trade-sizing directives (`LONG_RELATIVE_BTC`, `HALF_SIZE` stripped).
3. Unconditional `{0, 1}` Brier resolution — `risk_watch_triggers` alert only and NEVER exclude predictions.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .identity import CanonicalAsset


class ResearchClassification(StrEnum):
    EMPIRICAL_DISCREPANCY_MONITORING = "EMPIRICAL_DISCREPANCY_MONITORING"
    CRUX_EVENT_FORECAST = "CRUX_EVENT_FORECAST"
    STRUCTURAL_RISK_FLAG = "STRUCTURAL_RISK_FLAG"


# --- 6 Pinned Typed JSON Oracle Templates (Zero Custom String DSL) ---

class RelativeReturnOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["relative_return_threshold"] = "relative_return_threshold"
    asset_symbol: str
    benchmark_symbol: Literal["BTC/USDT", "ETH/USDT", "SOL/USDT"] = "BTC/USDT"
    operator: Literal[">=", "<=", ">", "<"]
    excess_return_bps: str = Field(..., description="Decimal string basis points")


class ProtocolNetRevenueOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["protocol_net_revenue_ratio"] = "protocol_net_revenue_ratio"
    defillama_slug: str
    window_days: Literal[7, 30, 90] = 30
    operator: Literal[">=", "<=", ">", "<"]
    threshold_ratio: str = Field(..., description="Decimal string ratio, e.g. '0.10' or '1.00'")


class OnchainSupplyFlowOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["onchain_supply_flow_threshold"] = "onchain_supply_flow_threshold"
    chain_id: str
    watched_address: str
    window_days: int = Field(default=30, ge=1, le=180)
    operator: Literal[">=", "<=", ">", "<"]
    threshold_tokens: str = Field(..., description="Decimal string normalized token amount")


class GovernanceProposalOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["governance_proposal_outcome"] = "governance_proposal_outcome"
    platform: Literal["snapshot", "tally"]
    space_or_governor: str
    proposal_id: str
    expected_state: Literal["PASSED", "DEFEATED", "EXECUTED"]


class ContractControlPlaneOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["contract_control_plane_state"] = "contract_control_plane_state"
    chain_id: str
    contract_address: str
    invariant: Literal[
        "implementation_unchanged",
        "safe_threshold_gte_3",
        "timelock_delay_gte_48h",
        "solana_mint_authority_revoked",
        "solana_freeze_authority_revoked",
    ]
    baseline_value: str | None = None


class PredictionMarketOracle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: Literal["prediction_market_resolution"] = "prediction_market_resolution"
    venue: Literal["polymarket", "kalshi"]
    market_id: str
    expected_outcome: Literal["YES", "NO"]


OracleTemplate = Annotated[
    Union[
        RelativeReturnOracle,
        ProtocolNetRevenueOracle,
        OnchainSupplyFlowOracle,
        GovernanceProposalOracle,
        ContractControlPlaneOracle,
        PredictionMarketOracle,
    ],
    Field(discriminator="template_id"),
]


class UnresolvedCrux(BaseModel):
    """Explicit empirical disagreement surfaced by Blind Blue vs. Red FinCom adjudication (00 Section 2.2)."""

    model_config = ConfigDict(extra="forbid")

    crux_id: str = Field(..., pattern=r"^CRUX-[0-9]{1,3}$")
    empirical_variable: str = Field(..., min_length=3, max_length=200)
    bull_mechanism_cited: str = Field(..., min_length=5, max_length=400)
    bear_mechanism_cited: str = Field(..., min_length=5, max_length=400)
    valuation_sensitivity_pct: Decimal = Field(default=Decimal("25.0"), ge=Decimal("0"), le=Decimal("100"))


class FalsifiablePrediction(BaseModel):
    """Unconditionally scored binary event forecast (resolves strictly to 0 or 1)."""

    model_config = ConfigDict(extra="forbid")

    pred_id: str = Field(..., pattern=r"^P[0-9]{1,3}$")
    question: str = Field(..., min_length=10, max_length=400)
    p_model: Decimal = Field(..., ge=Decimal("0.01"), le=Decimal("0.99"))
    p_baseline: Decimal = Field(..., ge=Decimal("0.01"), le=Decimal("0.99"))
    baseline_source: str = Field(..., min_length=3, max_length=128)
    resolve_at_utc: datetime
    unconditional_brier_inclusion: Literal[True] = True
    oracle_template: OracleTemplate

    @field_validator("resolve_at_utc")
    @classmethod
    def _ensure_tz(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class RiskWatchTrigger(BaseModel):
    """Operational alert trigger — explicitly decoupled from Brier inclusion (V4.3)."""

    model_config = ConfigDict(extra="forbid")

    watch_id: str = Field(..., pattern=r"^RW[0-9]{1,3}$")
    description: str = Field(..., min_length=5, max_length=300)
    metric: str
    operator: Literal["<", "<=", ">", ">=", "=="]
    threshold: str
    exempts_brier_resolution: Literal[False] = False


class AuditProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    models_used: dict[str, str]
    evidence_receipts: list[str] = Field(..., min_length=1)


class CruxForecastContract(BaseModel):
    """Canonical impersonal verifiable research & forecast record."""

    model_config = ConfigDict(extra="forbid")

    contract_id: str = Field(..., pattern=r"^CRUX-[0-9]{4}-[0-9]{2}-[0-9]{4}$")
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    canonical_asset: CanonicalAsset
    playbook_git_sha: str
    research_classification: ResearchClassification
    consensus_verified_facts: list[str] = Field(..., min_length=1)
    unresolved_cruxes: list[UnresolvedCrux] = Field(default_factory=list)
    falsifiable_predictions: list[FalsifiablePrediction] = Field(..., min_length=1)
    risk_watch_triggers: list[RiskWatchTrigger] = Field(default_factory=list)
    audit_provenance: AuditProvenance

    def compute_commit_sha256(self) -> str:
        payload = self.model_dump_json(exclude_none=False)
        canonical = json.dumps(json.loads(payload), sort_keys=True)
        return hashlib.sha256(canonical.encode()).hexdigest()
