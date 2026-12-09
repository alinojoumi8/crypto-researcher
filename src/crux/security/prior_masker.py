"""User-Prior Masker (Gate V4.1 & Week 1 red-team note on UPM -> AU typed boundary).

Strips directional/sycophantic framing from human queries before specialist dispatch AND
emits strictly typed canonical task parameters (NEVER raw user text) to code-executing AU.
"""

from __future__ import annotations

import re
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from ..schemas.identity import CanonicalAsset


class AuditScope(StrEnum):
    FULL_FORENSIC = "full_forensic"
    ADMIN_PROXY_ONLY = "admin_proxy_only"
    LIQUIDITY_ONLY = "liquidity_only"
    ECONOMICS_ONLY = "economics_only"


class DeterministicTaskSpec(BaseModel):
    """Strict typed input passed to deterministic code-executing verifiers (ZERO raw user text)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol_slug: str
    canonical_asset: CanonicalAsset
    audit_scope: AuditScope = AuditScope.FULL_FORENSIC


class MaskedQuery(BaseModel):
    """Neutralized prompt for synthesis stages + strictly typed spec for deterministic AU."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task_spec: DeterministicTaskSpec
    neutral_research_question: str
    bias_stripped: bool


_DIRECTIONAL_PATTERNS = [
    re.compile(r"\b(10x|100x|moon|pump|guaranteed|safe bet|definitely bullish|bullish|bearish|short it|long it|buy|sell|rug|scam|trash)\b", re.IGNORECASE),
    re.compile(r"\b(prove\s+(it|this)\s+is\s+(safe|a\s+scam|undervalued|overvalued))\b", re.IGNORECASE),
    re.compile(r"\b(i\s+hold|i\s+own|my\s+bag|i\s+am\s+long|i\s+am\s+short)\b", re.IGNORECASE),
]


def mask_user_query(
    *,
    protocol_slug: str,
    canonical_asset: CanonicalAsset,
    raw_user_prompt: str | None = None,
    audit_scope: AuditScope = AuditScope.FULL_FORENSIC,
) -> MaskedQuery:
    """Strip directional framing and build a neutral, impersonal research mandate."""
    bias_found = False
    if raw_user_prompt:
        bias_found = any(pat.search(raw_user_prompt) for pat in _DIRECTIONAL_PATTERNS)

    neutral_question = (
        f"Perform an objective, receipt-verified forensic audit of {protocol_slug} "
        f"({canonical_asset.chain_id} / {canonical_asset.token_address}) covering contract control planes, "
        f"deduplicated economics, executable exit liquidity, and governance/code velocity."
    )
    return MaskedQuery(
        task_spec=DeterministicTaskSpec(
            protocol_slug=protocol_slug,
            canonical_asset=canonical_asset,
            audit_scope=audit_scope,
        ),
        neutral_research_question=neutral_question,
        bias_stripped=bias_found,
    )
