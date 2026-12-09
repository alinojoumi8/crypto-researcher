"""Canonical typed schemas for Crux v2 (strict Pydantic v2, zero float math)."""

from .claims import BiTemporalClaim
from .discrepancy import DiscrepancyRecord, DiscrepancySeverity, DiscrepancyStatus
from .forecast import (
    ContractControlPlaneOracle,
    CruxForecastContract,
    FalsifiablePrediction,
    GovernanceProposalOracle,
    OnchainSupplyFlowOracle,
    OracleTemplate,
    PredictionMarketOracle,
    ProtocolNetRevenueOracle,
    RelativeReturnOracle,
    ResearchClassification,
    RiskWatchTrigger,
)
from .identity import CanonicalAsset, build_tradoor_deep_link
from .receipts import CalcReceipt, EvidenceReceipt, EvidenceStatus

__all__ = [
    "BiTemporalClaim",
    "CalcReceipt",
    "CanonicalAsset",
    "ContractControlPlaneOracle",
    "CruxForecastContract",
    "DiscrepancyRecord",
    "DiscrepancySeverity",
    "DiscrepancyStatus",
    "EvidenceReceipt",
    "EvidenceStatus",
    "FalsifiablePrediction",
    "GovernanceProposalOracle",
    "OnchainSupplyFlowOracle",
    "OracleTemplate",
    "PredictionMarketOracle",
    "ProtocolNetRevenueOracle",
    "RelativeReturnOracle",
    "ResearchClassification",
    "RiskWatchTrigger",
    "build_tradoor_deep_link",
]
