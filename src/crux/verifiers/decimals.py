"""Exact decimal.Decimal token unit normalization (Gate V2.1 — zero float math)."""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal


def scale_token_amount(raw_units: int, decimals: int) -> Decimal:
    """Convert raw integer base units using live on-chain decimals() with zero float loss."""
    if raw_units < 0:
        raise ValueError(f"Token raw_units must be non-negative, got {raw_units}")
    if not (0 <= decimals <= 36):
        raise ValueError(f"Token decimals out of valid range [0, 36]: {decimals}")
    divisor = Decimal(10) ** decimals
    return Decimal(raw_units) / divisor


def compute_usd_value(raw_units: int, decimals: int, price_usd: Decimal | str) -> Decimal:
    """Compute exact USD value quantized to cents using banker's rounding."""
    qty = scale_token_amount(raw_units, decimals)
    price = price_usd if isinstance(price_usd, Decimal) else Decimal(price_usd)
    if price < 0:
        raise ValueError("USD price cannot be negative")
    return (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


def assert_supply_bounds(*, circulating: Decimal, total: Decimal) -> None:
    """Deterministic unit assertion catching decimal mismatch / mis-scaled supply bugs."""
    if circulating < 0 or total <= 0:
        raise AssertionError(f"Invalid supply signs: circulating={circulating}, total={total}")
    if circulating > total:
        raise AssertionError(f"Circulating supply ({circulating}) exceeds total supply ({total})")
