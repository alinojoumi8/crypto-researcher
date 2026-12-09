"""Mandatory Live External Integration CI Suite (Gate V7.2 — ZERO MOCKS).

Executes real network probes against live EVM RPC, Solana RPC, Sourcify v2, DefiLlama Free (200 & 402),
Hyperliquid L2 book, and Polymarket Gamma API, proving end-to-end receipt generation and Gate D2 pass.
"""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

import pytest

from crux.gates.citation_linter import lint_markdown_output
from crux.llm import load_local_env
from crux.ratchet.baselines import (
    fetch_deribit_implied_prob,
    fetch_kalshi_baseline,
    fetch_polymarket_baseline,
)
from crux.registry import load_registry
from crux.schemas.receipts import EvidenceStatus
from crux.security.ssrf import safe_http_get
from crux.verifiers.evm_proxy_admin_audit import _check_safe_multisig, run_evm_proxy_admin_audit
from crux.verifiers.exit_liquidity_audit import run_exit_liquidity_audit
from crux.verifiers.protocol_economics_audit import run_protocol_economics_audit
from crux.verifiers.solana_mint_authority_audit import run_solana_mint_authority_audit


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_evm_usdc_6_decimals_and_eip1967_proxy() -> None:
    """Live Ethereum RPC + Sourcify v2: USDC must return decimals=6 and an active EIP-1967 implementation."""
    reg = load_registry(Path("crux-vault"))
    receipt, discs = await run_evm_proxy_admin_audit(reg["usdc-ethereum"])
    assert receipt.status == EvidenceStatus.VERIFIED, f"Unexpected failure: {receipt.failure_reason}"
    assert receipt.extracted_metrics.get("live_decimals") == "6"
    assert receipt.extracted_metrics.get("is_upgradeable_proxy") == "true"
    assert receipt.extracted_metrics.get("eip1967_implementation", "").startswith("0x")
    assert len(discs) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_solana_pyusd_token2022_extensions() -> None:
    """Live Solana Mainnet RPC: PYUSD mint must be detected as Token-2022 with live decimals=6 & extensions."""
    reg = load_registry(Path("crux-vault"))
    receipt, discs = await run_solana_mint_authority_audit(reg["pyusd-solana"])
    assert receipt.status == EvidenceStatus.VERIFIED, f"Unexpected failure: {receipt.failure_reason}"
    assert receipt.extracted_metrics.get("is_token_2022") == "true"
    assert receipt.extracted_metrics.get("live_decimals") == "6"
    assert int(receipt.extracted_metrics.get("extension_count", "0")) >= 1
    assert len(discs) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_defillama_free_200_and_emissions_402_fail_closed() -> None:
    """Live DefiLlama Free: Aave TVL & fees return VERIFIED; /emissions returns HTTP 402 paywall cleanly."""
    reg = load_registry(Path("crux-vault"))
    receipts, _ = await run_protocol_economics_audit(reg["aave"])
    assert len(receipts) == 2
    assert all(r.status == EvidenceStatus.VERIFIED for r in receipts)
    tvl_r = receipts[0]
    assert float(tvl_r.extracted_metrics["net_deduplicated_tvl_usd"]) > 1_000_000_000

    # Verify real paywall cliff (/emissions returns 402 on free keyless tier)
    em_resp = await safe_http_get("https://api.llama.fi/emissions", allow_hosts={"api.llama.fi"})
    assert em_resp.status_code in {402, 403, 404}


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_hyperliquid_l2book_and_polymarket_gamma() -> None:
    """Live Hyperliquid HYPE L2 exit liquidity + Polymarket keyless Gamma read + Gate D2 lint."""
    reg = load_registry(Path("crux-vault"))
    liq_rcpt, _ = await run_exit_liquidity_audit(reg["hyperliquid"])
    assert liq_rcpt.status == EvidenceStatus.VERIFIED, f"HL L2 failed: {liq_rcpt.failure_reason}"
    assert float(liq_rcpt.extracted_metrics["cex_depth_plus_minus_2pct_usd"]) > 0

    # Confirm Gate D2 passes live receipt-backed markdown
    md = (
        f"- Hyperliquid HYPE +-2% depth verified at ${liq_rcpt.extracted_metrics['cex_depth_plus_minus_2pct_usd']} "
        f"[{liq_rcpt.receipt_id}].\n"
    )
    lint = lint_markdown_output(md, {liq_rcpt.receipt_id: liq_rcpt})
    assert lint.passed is True, f"Gate D2 failed unexpectedly: {lint.violations}"

    pm_resp = await safe_http_get(
        "https://gamma-api.polymarket.com/markets?limit=1&active=true",
        allow_hosts={"gamma-api.polymarket.com"},
    )
    assert pm_resp.status_code == 200
    assert isinstance(pm_resp.json(), list) and len(pm_resp.json()) >= 1


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_configured_keys_helius_etherscan_safe_hypersync() -> None:
    """Verify configured live API keys (Helius, Etherscan v2, Safe API, Envio HyperSync) without leaking secrets."""
    load_local_env()
    reg = load_registry(Path("crux-vault"))

    # 1. Helius Solana RPC (if configured, ensure it actually routed through Helius & never leaked key in source_id)
    sol_r, _ = await run_solana_mint_authority_audit(reg["pyusd-solana"])
    assert sol_r.status == EvidenceStatus.VERIFIED
    if "helius" in os.getenv("HELIUS_SOLANA_RPC_URL", ""):
        assert "helius" in sol_r.source_id
        assert "api-key" not in sol_r.source_id

    # 2. Etherscan API v2 (on USDC implementation)
    if os.getenv("ETHERSCAN_API_KEY"):
        evm_r, _ = await run_evm_proxy_admin_audit(reg["usdc-ethereum"])
        assert evm_r.status == EvidenceStatus.VERIFIED
        assert evm_r.extracted_metrics.get("etherscan_v2_verified") == "true"

    # 3. Safe Transaction Service API (pass lowercase address to prove automatic EIP-55 checksumming works live!)
    if os.getenv("SAFE_API_KEY"):
        safe_info = await _check_safe_multisig("eth", "0x849d52316331967b6ff1198e5e32a0eb168d039d")
        assert safe_info is not None and safe_info["threshold"] >= 1 and safe_info["owners_count"] >= 1

    # 4. GitHub authenticated rate limit (5,000 req/hr when GITHUB_TOKEN is set)
    if gh_tok := os.getenv("GITHUB_TOKEN"):
        gh_resp = await safe_http_get(
            "https://api.github.com/rate_limit",
            allow_hosts={"api.github.com"},
            headers={"Authorization": f"Bearer {gh_tok}"},
        )
        assert gh_resp.status_code == 200
        assert int(gh_resp.json()["rate"]["limit"]) >= 5000


@pytest.mark.live
@pytest.mark.asyncio
async def test_live_phase3_polymarket_kalshi_deribit_baselines() -> None:
    """CRUX-19 & Gate V7.2: Live keyless probability anchors from Polymarket, Kalshi, and Deribit BTC options."""
    pm = await fetch_polymarket_baseline(query="bitcoin")
    assert pm is not None and Decimal("0.01") <= pm.p_baseline <= Decimal("0.99")
    assert pm.receipt.status == EvidenceStatus.VERIFIED

    der = await fetch_deribit_implied_prob(currency="BTC", target_multiplier=1.10, horizon_days=30)
    assert der is not None and Decimal("0.01") <= der.p_baseline <= Decimal("0.99")
    assert float(der.receipt.extracted_metrics["spot_usd"]) > 10_000

    # Kalshi public markets (verify live response or clean None if geo/rate-limited)
    kal = await fetch_kalshi_baseline()
    if kal is not None:
        assert Decimal("0.01") <= kal.p_baseline <= Decimal("0.99")
