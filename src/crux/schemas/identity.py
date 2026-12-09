"""Canonical asset identity & 5-LOC Tradoor chart deep-link builder (Gates V1.2, A6)."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from Crypto.Hash import keccak
from pydantic import BaseModel, ConfigDict, Field, field_validator

_EVM_ADDR_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
_SOL_BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
_NATIVE_RE = re.compile(r"^native:[A-Z0-9_-]{2,16}$")


def to_checksum_address(address: str) -> str:
    """Convert any 0x EVM address into canonical EIP-55 mixed-case checksum format."""
    if not _EVM_ADDR_RE.match(address):
        raise ValueError(f"Not a valid 40-hex EVM address: {address}")
    lower = address[2:].lower()
    digest = keccak.new(digest_bits=256, data=lower.encode("ascii")).hexdigest()
    chars = [c.upper() if int(digest[i], 16) >= 8 else c for i, c in enumerate(lower)]
    return "0x" + "".join(chars)


def build_tradoor_deep_link(market: str | None, tf: str = "4h") -> str | None:
    """Emit a zero-coupling Tradoor chart deep-link (5-LOC MVP integration)."""
    if not market:
        return None
    qs = urlencode({"market": market, "tf": tf})
    return f"https://tradoorterminal.com/?{qs}"


class CanonicalAsset(BaseModel):
    """Canonical multi-chain asset key enforcing (chain_id, address) uniqueness (V1.2)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol_slug: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-z0-9-]+$")
    chain_id: str = Field(..., description="CAIP-2 style chain identifier, e.g. eip155:1 or solana:mainnet-beta")
    token_address: str = Field(..., description="EVM 0x address, Solana base58 mint, or native:<SYMBOL>")
    decimals: int | None = Field(default=None, ge=0, le=36)
    tradoor_deep_link: str | None = None

    @field_validator("token_address")
    @classmethod
    def _validate_address(cls, v: str, info) -> str:
        chain_id: str = info.data.get("chain_id", "")
        if chain_id.startswith("eip155:"):
            if not _EVM_ADDR_RE.match(v):
                raise ValueError(f"Invalid EVM address for {chain_id}: {v}")
        elif chain_id.startswith("solana:"):
            if not _SOL_BASE58_RE.match(v):
                raise ValueError(f"Invalid Solana base58 mint for {chain_id}: {v}")
        else:
            if not (_NATIVE_RE.match(v) or _EVM_ADDR_RE.match(v) or _SOL_BASE58_RE.match(v)):
                raise ValueError(f"Unsupported canonical address format for {chain_id}: {v}")
        return v
