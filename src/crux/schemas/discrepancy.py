"""Forensic Truth-vs-Narrative DiscrepancyRecord schema."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class DiscrepancyStatus(StrEnum):
    PASS = "PASS"
    WARN = "WARN"
    CONTRADICTION = "CONTRADICTION"
    UNVERIFIED = "UNVERIFIED"


class DiscrepancySeverity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DiscrepancyRecord(BaseModel):
    """Structured verdict comparing a narrative claim or invariant against deterministic receipts."""

    model_config = ConfigDict(extra="forbid")

    discrepancy_id: str = Field(..., min_length=4, max_length=64)
    protocol_slug: str = Field(..., pattern=r"^[a-z0-9-]+$")
    domain: str = Field(..., description="admin_proxy | solana_mint | economics_tvl | exit_liquidity | github_gov | narrative_diff")
    narrative_claim: str = Field(..., min_length=3, max_length=600)
    verified_reality: str = Field(..., min_length=3, max_length=800)
    status: DiscrepancyStatus
    severity: DiscrepancySeverity
    receipt_ids: list[str] = Field(..., min_length=1)
    observed_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
