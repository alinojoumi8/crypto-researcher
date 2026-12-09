# Crux Forensic Dossier: Synthetix (`synthetix`)

- **Canonical Asset:** `eip155:1` / `0xC011a73ee8576Fb46F5E1c5751cA3B9Fe0af2a6F`
- **Category / Tier:** `perp_dex` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:38Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ASNXUSDT&tf=4h

## Verified Deterministic Receipts

- [E-1eda6c96cb5c] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-1eda6c96cb5c]
  - `is_upgradeable_proxy`: `false` [E-1eda6c96cb5c]
  - `proxy_standard`: `none` [E-1eda6c96cb5c]
  - `sourcify_verified`: `true` [E-1eda6c96cb5c]
  - `etherscan_v2_verified`: `true` [E-1eda6c96cb5c]
  - `source_verified_any`: `true` [E-1eda6c96cb5c]
  - `live_decimals`: `18` [E-1eda6c96cb5c]
  - `contract_name`: `ProxyERC20` [E-1eda6c96cb5c]
- [E-9f7fdc24517b] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:36Z`):
  - `gross_tvl_usd`: $719658.00 [E-9f7fdc24517b]
  - `net_deduplicated_tvl_usd`: $719658.00 [E-9f7fdc24517b]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-9f7fdc24517b]
  - `excluded_tvl_pct`: 0.0% [E-9f7fdc24517b]
- [E-b16ccecee8d8] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:36Z`):
  - `fees_24h_usd`: $93.00 [E-b16ccecee8d8]
  - `fees_30d_usd`: $5266.00 [E-b16ccecee8d8]
  - `annualized_fees_usd`: $63192.00 [E-b16ccecee8d8]
- [E-b882a700c21d] `exit_liquidity_audit.py` (`binance_depth:SNXUSDT`, pinned `2026-12-09T04:49:37Z`):
  - `mid_price_usd`: $0.1161 [E-b882a700c21d]
  - `cex_depth_plus_minus_2pct_usd`: $36435.05 [E-b882a700c21d]
  - `elr_probe_size_usd`: $250000 [E-b882a700c21d]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-b882a700c21d]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-b882a700c21d]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-b882a700c21d]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-b882a700c21d]
- [E-bd03b03706e7] `github_governance_audit.py` (`github_commits:Synthetixio/synthetix-v3`, pinned `2026-12-09T04:49:38Z`):
  - `commits_90d_total`: `0` [E-bd03b03706e7]
  - `commits_90d_substantive`: `0` [E-bd03b03706e7]
  - `unique_core_authors_90d`: `0` [E-bd03b03706e7]
  - `commit_noise_pct`: 0.0% [E-bd03b03706e7]
- [E-c603f46fca93] `github_governance_audit.py` (`snapshot_graphql:snxgov.eth`, pinned `2026-12-09T04:49:38Z`):
  - `recent_proposals_checked`: `5` [E-c603f46fca93]
  - `latest_proposal_votes`: `4` [E-c603f46fca93]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:SNXUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$36435.05) [E-b882a700c21d].
