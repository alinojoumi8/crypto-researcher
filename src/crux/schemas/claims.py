"""Bi-temporal claim schema for the Living Protocol Wiki (Phase 2 ready, schema-locked in Phase 1)."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class BiTemporalClaim(BaseModel):
    """Tracks both world validity time (valid_from/valid_to) and ingestion time (ingested_at)."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(..., min_length=4, max_length=64)
    protocol_slug: str = Field(..., pattern=r"^[a-z0-9-]+$")
    claim_key: str = Field(..., min_length=2, max_length=128)
    claim_value: str = Field(..., min_length=1, max_length=1000)
    receipt_ids: list[str] = Field(..., min_length=1)
    valid_from_utc: datetime
    valid_to_utc: datetime | None = None
    ingested_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    superseded_by: str | None = None
