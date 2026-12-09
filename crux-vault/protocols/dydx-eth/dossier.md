# Crux Forensic Dossier: dYdX (Bridge Migration Benchmark) (`dydx-eth`)

- **Canonical Asset:** `eip155:1` / `0x92D6C1e31e14520e676a687F0a93788B716BEff5`
- **Category / Tier:** `perp_dex` / `high_complexity`
- **Generated (UTC):** 2026-12-09T04:50:06Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ADYDXUSDT&tf=4h

## Verified Deterministic Receipts

- [E-7c9e7e5e8d44] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590355:0x4a6ba74e349d`):
  - `block_number`: `26590355` [E-7c9e7e5e8d44]
  - `is_upgradeable_proxy`: `false` [E-7c9e7e5e8d44]
  - `proxy_standard`: `none` [E-7c9e7e5e8d44]
  - `sourcify_verified`: `true` [E-7c9e7e5e8d44]
  - `etherscan_v2_verified`: `true` [E-7c9e7e5e8d44]
  - `source_verified_any`: `true` [E-7c9e7e5e8d44]
  - `live_decimals`: `18` [E-7c9e7e5e8d44]
  - `contract_name`: `DydxToken` [E-7c9e7e5e8d44]
- [E-e08def6c7448] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:05Z`):
  - `gross_tvl_usd`: $59343325.00 [E-e08def6c7448]
  - `net_deduplicated_tvl_usd`: $59343325.00 [E-e08def6c7448]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-e08def6c7448]
  - `excluded_tvl_pct`: 0.0% [E-e08def6c7448]
- [E-1e90cd852421] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:05Z`):
  - `fees_24h_usd`: $9484.00 [E-1e90cd852421]
  - `fees_30d_usd`: $209406.00 [E-1e90cd852421]
  - `annualized_fees_usd`: $2512872.00 [E-1e90cd852421]
- [E-5616e2573af8] `exit_liquidity_audit.py` (`binance_depth:DYDXUSDT`, pinned `2026-12-09T04:50:05Z`):
  - `mid_price_usd`: $0.0528 [E-5616e2573af8]
  - `cex_depth_plus_minus_2pct_usd`: $81048.22 [E-5616e2573af8]
  - `elr_probe_size_usd`: $250000 [E-5616e2573af8]
  - `sell_impact_50k_bps`: 245.5 bps [E-5616e2573af8]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-5616e2573af8]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-5616e2573af8]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-5616e2573af8]
- [E-14aad12e8d4c] `github_governance_audit.py` (`github_commits:dydxprotocol/v4-chain`, pinned `2026-12-09T04:50:06Z`):
  - `commits_90d_total`: `55` [E-14aad12e8d4c]
  - `commits_90d_substantive`: `54` [E-14aad12e8d4c]
  - `unique_core_authors_90d`: `5` [E-14aad12e8d4c]
  - `commit_noise_pct`: 1.8% [E-14aad12e8d4c]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:DYDXUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$81048.22) [E-5616e2573af8].
