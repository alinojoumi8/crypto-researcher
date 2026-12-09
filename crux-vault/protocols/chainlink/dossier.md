# Crux Forensic Dossier: Chainlink (`chainlink`)

- **Canonical Asset:** `eip155:1` / `0x514910771AF9Ca656af840dff83E8264EcF986CA`
- **Category / Tier:** `oracle_infra` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:38Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ALINKUSDT&tf=4h

## Verified Deterministic Receipts

- [E-99e4aabd73de] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-99e4aabd73de]
  - `is_upgradeable_proxy`: `false` [E-99e4aabd73de]
  - `proxy_standard`: `none` [E-99e4aabd73de]
  - `sourcify_verified`: `true` [E-99e4aabd73de]
  - `etherscan_v2_verified`: `true` [E-99e4aabd73de]
  - `source_verified_any`: `true` [E-99e4aabd73de]
  - `live_decimals`: `18` [E-99e4aabd73de]
  - `contract_name`: `LinkToken` [E-99e4aabd73de]
- [E-6606ba990cc2] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:34Z`):
  - `gross_tvl_usd`: $2200156502.00 [E-6606ba990cc2]
  - `net_deduplicated_tvl_usd`: $1575193532.00 [E-6606ba990cc2]
  - `excluded_double_or_borrowed_tvl_usd`: $624962970.00 [E-6606ba990cc2]
  - `excluded_tvl_pct`: 28.4% [E-6606ba990cc2]
- [E-aa895accd8e9] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:34Z`):
  - `fees_24h_usd`: $2867.00 [E-aa895accd8e9]
  - `fees_30d_usd`: $4609229.00 [E-aa895accd8e9]
  - `annualized_fees_usd`: $55310748.00 [E-aa895accd8e9]
- [E-369be6f70ad7] `exit_liquidity_audit.py` (`binance_depth:LINKUSDT`, pinned `2026-12-09T04:49:37Z`):
  - `mid_price_usd`: $7.1855 [E-369be6f70ad7]
  - `cex_depth_plus_minus_2pct_usd`: $540302.42 [E-369be6f70ad7]
  - `elr_probe_size_usd`: $250000 [E-369be6f70ad7]
  - `sell_impact_50k_bps`: 6.7 bps [E-369be6f70ad7]
  - `sell_impact_250k_bps`: 24.0 bps [E-369be6f70ad7]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-369be6f70ad7]
  - `executable_liquidity_ratio_250k`: `0.9976` [E-369be6f70ad7]
- [E-0e2a2c244b9d] `github_governance_audit.py` (`github_commits:smartcontractkit/chainlink`, pinned `2026-12-09T04:49:37Z`):
  - `commits_90d_total`: `100` [E-0e2a2c244b9d]
  - `commits_90d_substantive`: `81` [E-0e2a2c244b9d]
  - `unique_core_authors_90d`: `26` [E-0e2a2c244b9d]
  - `commit_noise_pct`: 19.0% [E-0e2a2c244b9d]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 28.4% of gross TVL ($2200156502.00) sits in excluded borrowed/staking/double-counted buckets ($624962970.00); net deduplicated TVL is $1575193532.00 [E-6606ba990cc2].
