"""Content-addressed EvidenceReceipt and CalcReceipt schemas (Gates V1.1, V1.3, V2.1)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .identity import CanonicalAsset


class EvidenceStatus(StrEnum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"


class EvidenceReceipt(BaseModel):
    """Immutable SHA-256 stamped evidence artifact written to disk before LLM consumption."""

    model_config = ConfigDict(extra="forbid")

    receipt_id: str = Field(..., pattern=r"^E-[a-f0-9]{12}$")
    canonical_asset: CanonicalAsset
    verifier_name: str = Field(..., min_length=1, max_length=128)
    script_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    source_id: str = Field(..., min_length=1, max_length=128)
    block_or_bar_ts: str = Field(..., min_length=1, description="Pinned block number/hash or UTC bar timestamp (never 'latest')")
    observed_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    freshness_ttl_sec: int = Field(default=3600, ge=60, le=604800)
    status: EvidenceStatus
    failure_reason: str | None = None
    raw_payload_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    replay_command: str | None = None
    extracted_metrics: dict[str, str] = Field(
        default_factory=dict,
        description="Exact stringified Decimal or canonical scalar values (never raw floats).",
    )
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("block_or_bar_ts")
    @classmethod
    def _reject_latest(cls, v: str) -> str:
        if v.strip().lower() in {"latest", "pending", "finalized"}:
            raise ValueError("block_or_bar_ts must be a pinned block number/hash or ISO timestamp, never 'latest'")
        return v

    @model_validator(mode="after")
    def _check_unverified_reason(self) -> EvidenceReceipt:
        if self.status == EvidenceStatus.UNVERIFIED and not self.failure_reason:
            raise ValueError("UNVERIFIED receipts must specify failure_reason")
        return self

    def is_fresh(self, now: datetime | None = None) -> bool:
        ref = now or datetime.now(timezone.utc)
        obs = self.observed_at_utc
        if obs.tzinfo is None:
            obs = obs.replace(tzinfo=timezone.utc)
        return (ref - obs).total_seconds() <= self.freshness_ttl_sec

    def get_decimal(self, key: str) -> Decimal | None:
        raw = self.extracted_metrics.get(key)
        if raw is None:
            return None
        try:
            return Decimal(raw)
        except InvalidOperation:
            return None

    @staticmethod
    def make_receipt_id(payload: bytes, verifier_name: str, block_or_bar_ts: str) -> tuple[str, str]:
        payload_hash = hashlib.sha256(payload).hexdigest()
        rid_hash = hashlib.sha256(f"{verifier_name}:{block_or_bar_ts}:{payload_hash}".encode()).hexdigest()[:12]
        return f"E-{rid_hash}", payload_hash


class CalcReceipt(BaseModel):
    """Deterministic Python sandbox calculation receipt (zero LLM mental math)."""

    model_config = ConfigDict(extra="forbid")

    calc_receipt_id: str = Field(..., pattern=r"^C-[a-f0-9]{12}$")
    input_receipt_ids: list[str] = Field(..., min_length=1)
    script_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    observed_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    stdout_metrics: dict[str, str]
    assertions_passed: bool

    @staticmethod
    def compute_id(input_ids: list[str], script_sha256: str, metrics: dict[str, str]) -> str:
        canonical = json.dumps({"in": sorted(input_ids), "s": script_sha256, "m": metrics}, sort_keys=True)
        return "C-" + hashlib.sha256(canonical.encode()).hexdigest()[:12]
