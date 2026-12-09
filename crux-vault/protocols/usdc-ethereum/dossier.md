# Crux Forensic Dossier: USD Coin (6-Decimal Upgradeable Proxy Benchmark) (`usdc-ethereum`)

- **Canonical Asset:** `eip155:1` / `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`
- **Category / Tier:** `stablecoin_proxy` / `control_benchmark`
- **Generated (UTC):** 2026-12-02T23:53:25Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3AUSDCUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
USDC-Ethereum is a live upgradeable proxy (zeppelinos_legacy) at 0xA0b8...eB48, delegating to impl 0x43506849D7C04F9138D1A2050bbF3A0c054402dd, contract FiatTokenV2_2, 6 decimals, Sourcify-matched and Etherscan-v2-verified at block 26545848 [E-520e40833316]. The control plane reports admin=none, so upgrade authority is not directly observable on-chain.

### Verified Discrepancies & Risk Structure
- Admin/proxy: WARN MEDIUM — upgradeable proxy with no on-chain admin surfaced [E-520e40833316].
- Economics: DefiLlama /protocol and /summary/fees both returned HTTP 400, so fee/revenue metrics remain [UNVERIFIED] [E-ce332ef95385] [E-30841f821c0f].
- Exit liquidity (Binance USDCUSDT): mid $1.0010 [E-0083899ce2c9], ±2% depth $63460871.72 [E-0083899ce2c9], sell impact 250k 0.0 bps [E-0083899ce2c9], 1m 0.1 bps [E-0083899ce2c9], ELR 1.0000 [E-0083899ce2c9].
- Code velocity: 0 commits 90d [E-cb3aa988d592], 0 substantive, 0 authors, noise 0.0% [E-cb3aa988d592].

### Key Monitoring Crux
Watch the unresolved admin=none control plane and the zero 90d commit velocity [E-cb3aa988d592]; both concentrate upgrade risk in off-chain governance rather than observable on-chain signals.

## Verified Deterministic Receipts

- [E-520e40833316] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545848:0x645768d581dd`):
  - `block_number`: `26545848` [E-520e40833316]
  - `is_upgradeable_proxy`: `true` [E-520e40833316]
  - `proxy_standard`: `zeppelinos_legacy` [E-520e40833316]
  - `sourcify_verified`: `true` [E-520e40833316]
  - `etherscan_v2_verified`: `true` [E-520e40833316]
  - `source_verified_any`: `true` [E-520e40833316]
  - `live_decimals`: `6` [E-520e40833316]
  - `eip1967_implementation`: `0x43506849D7C04F9138D1A2050bbF3A0c054402dd` [E-520e40833316]
  - `contract_name`: `FiatTokenV2_2` [E-520e40833316]
- [E-ce332ef95385] `protocol_economics_audit.py` (`defillama_free:protocol`): [UNVERIFIED] — DefiLlama /protocol returned HTTP 400
- [E-30841f821c0f] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-0083899ce2c9] `exit_liquidity_audit.py` (`binance_depth:USDCUSDT`, pinned `2026-12-02T23:53:21Z`):
  - `mid_price_usd`: $1.0010 [E-0083899ce2c9]
  - `cex_depth_plus_minus_2pct_usd`: $63460871.72 [E-0083899ce2c9]
  - `elr_probe_size_usd`: $250000 [E-0083899ce2c9]
  - `sell_impact_50k_bps`: 0.0 bps [E-0083899ce2c9]
  - `sell_impact_250k_bps`: 0.0 bps [E-0083899ce2c9]
  - `sell_impact_1m_bps`: 0.1 bps [E-0083899ce2c9]
  - `executable_liquidity_ratio_250k`: `1.0000` [E-0083899ce2c9]
- [E-cb3aa988d592] `github_governance_audit.py` (`github_commits:circlefin/stablecoin-evm`, pinned `2026-12-02T23:53:21Z`):
  - `commits_90d_total`: `0` [E-cb3aa988d592]
  - `commits_90d_substantive`: `0` [E-cb3aa988d592]
  - `unique_core_authors_90d`: `0` [E-cb3aa988d592]
  - `commit_noise_pct`: 0.0% [E-cb3aa988d592]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 (zeppelinos_legacy) delegates to impl=0x43506849D7C04F9138D1A2050bbF3A0c054402dd admin=none (sourcify=match, etherscan_v2=verified, contract=FiatTokenV2_2) at block 26545848 [E-520e40833316].
