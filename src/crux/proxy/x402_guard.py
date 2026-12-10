"""Proxy-Isolated x402 USDC Micro-Payment Policy Guard (CRUX-15, Gates V3.1, V6.1).

SECURITY INVARIANT:
Lives strictly inside the external Read-Only Data Proxy — NEVER inside the agent sandbox.
Enforces hard caps: <= $0.25/call, <= $5.00/day, <= $25.00 disposable wallet balance,
and an explicit vendor HTTPS domain allow-list to block prompt-injected HTTP 402 drain attacks.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urlparse


class X402PolicyError(RuntimeError):
    """Raised whenever an x402 micro-payment request violates vendor or spend caps."""


DEFAULT_X402_ALLOW_HOSTS: frozenset[str] = frozenset(
    {
        "api.allium.so",
        "public-api.birdeye.so",
        "api.arkhamintelligence.com",
        "data.messari.io",
    }
)


@dataclass(frozen=True)
class X402Authorization:
    url: str
    host: str
    amount_usd: Decimal
    daily_spent_after_usd: Decimal
    wallet_remaining_usd: Decimal
    authorized_at_utc: datetime


class X402SpendGuard:
    """Fail-closed spend controller isolating x402 micropayments from the research runtime."""

    def __init__(
        self,
        *,
        allow_hosts: frozenset[str] = DEFAULT_X402_ALLOW_HOSTS,
        max_call_usd: Decimal = Decimal("0.25"),
        max_daily_usd: Decimal = Decimal("5.00"),
        disposable_wallet_balance_usd: Decimal = Decimal("25.00"),
    ) -> None:
        if max_call_usd > Decimal("0.25"):
            raise ValueError("Hard policy ceiling: max_call_usd cannot exceed $0.25")
        if max_daily_usd > Decimal("5.00"):
            raise ValueError("Hard policy ceiling: max_daily_usd cannot exceed $5.00")
        if disposable_wallet_balance_usd > Decimal("25.00"):
            raise ValueError("Hard policy ceiling: disposable wallet cannot exceed $25.00")

        self.allow_hosts = allow_hosts
        self.max_call_usd = max_call_usd
        self.max_daily_usd = max_daily_usd
        self._wallet_remaining = disposable_wallet_balance_usd
        self._daily_spent: dict[str, Decimal] = {}

    def validate_policy(
        self,
        *,
        url: str,
        demanded_usd: Decimal | str,
        now: datetime | None = None,
    ) -> tuple[str, Decimal, str, Decimal, datetime]:
        """Non-mutating policy check validating HTTPS, vendor allow-list, and spend ceilings."""
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise X402PolicyError(f"x402 requires HTTPS; rejected {parsed.scheme!r}")
        host = (parsed.hostname or "").lower()
        if host not in self.allow_hosts:
            raise X402PolicyError(f"x402 vendor {host!r} blocked (not in allow_hosts)")

        amt = demanded_usd if isinstance(demanded_usd, Decimal) else Decimal(demanded_usd)
        if amt <= 0:
            raise X402PolicyError(f"Invalid x402 payment amount: {amt}")
        if amt > self.max_call_usd:
            raise X402PolicyError(f"x402 per-call cap exceeded: ${amt} > ${self.max_call_usd}")

        ts = now or datetime.now(timezone.utc)
        day_key = ts.strftime("%Y-%m-%d")
        spent_today = self._daily_spent.get(day_key, Decimal("0"))
        if spent_today + amt > self.max_daily_usd:
            raise X402PolicyError(
                f"x402 daily cap exceeded: ${spent_today + amt} > ${self.max_daily_usd} on {day_key}"
            )
        if amt > self._wallet_remaining:
            raise X402PolicyError(
                f"x402 disposable wallet cap exhausted: requested ${amt}, remaining ${self._wallet_remaining}"
            )
        return host, amt, day_key, spent_today, ts

    def authorize_payment(
        self,
        *,
        url: str,
        demanded_usd: Decimal | str,
        now: datetime | None = None,
    ) -> X402Authorization:
        """Validate vendor allow-list and hard per-call/daily/wallet ceilings, then debit spend caps."""
        host, amt, day_key, spent_today, ts = self.validate_policy(url=url, demanded_usd=demanded_usd, now=now)
        self._daily_spent[day_key] = spent_today + amt
        self._wallet_remaining -= amt
        return X402Authorization(
            url=url,
            host=host,
            amount_usd=amt,
            daily_spent_after_usd=self._daily_spent[day_key],
            wallet_remaining_usd=self._wallet_remaining,
            authorized_at_utc=ts,
        )
