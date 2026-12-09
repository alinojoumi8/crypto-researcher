# Crux Forensic Dossier: Convex Finance (`convex`)

- **Canonical Asset:** `eip155:1` / `0x4e3FBD56CD56c3e72c1403e103b45Db9da5B9D2B`
- **Category / Tier:** `yield` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:44Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ACVXUSDT&tf=4h

## Verified Deterministic Receipts

- [E-bfe412f7cbd9] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-bfe412f7cbd9]
  - `is_upgradeable_proxy`: `false` [E-bfe412f7cbd9]
  - `proxy_standard`: `none` [E-bfe412f7cbd9]
  - `sourcify_verified`: `true` [E-bfe412f7cbd9]
  - `etherscan_v2_verified`: `true` [E-bfe412f7cbd9]
  - `source_verified_any`: `true` [E-bfe412f7cbd9]
  - `live_decimals`: `18` [E-bfe412f7cbd9]
  - `contract_name`: `ConvexToken` [E-bfe412f7cbd9]
- [E-5c2a7b8a1c72] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:41Z`):
  - `gross_tvl_usd`: $406341219.47 [E-5c2a7b8a1c72]
  - `net_deduplicated_tvl_usd`: $320430688.16 [E-5c2a7b8a1c72]
  - `excluded_double_or_borrowed_tvl_usd`: $85910531.31 [E-5c2a7b8a1c72]
  - `excluded_tvl_pct`: 21.1% [E-5c2a7b8a1c72]
- [E-81b6486b7f28] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:41Z`):
  - `fees_24h_usd`: $139772.00 [E-81b6486b7f28]
  - `fees_30d_usd`: $1277468.00 [E-81b6486b7f28]
  - `annualized_fees_usd`: $15329616.00 [E-81b6486b7f28]
- [E-6ff1996f5230] `exit_liquidity_audit.py` (`binance_depth:CVXUSDT`, pinned `2026-12-09T04:49:43Z`):
  - `mid_price_usd`: $0.8675 [E-6ff1996f5230]
  - `cex_depth_plus_minus_2pct_usd`: $37814.17 [E-6ff1996f5230]
  - `elr_probe_size_usd`: $250000 [E-6ff1996f5230]
  - `sell_impact_50k_bps`: 1107.0 bps [E-6ff1996f5230]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-6ff1996f5230]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-6ff1996f5230]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-6ff1996f5230]
- [E-beafcb779c61] `github_governance_audit.py` (`github_commits:convex-eth/platform`, pinned `2026-12-09T04:49:43Z`):
  - `commits_90d_total`: `0` [E-beafcb779c61]
  - `commits_90d_substantive`: `0` [E-beafcb779c61]
  - `unique_core_authors_90d`: `0` [E-beafcb779c61]
  - `commit_noise_pct`: 0.0% [E-beafcb779c61]
- [E-5ee22410c24e] `github_governance_audit.py` (`snapshot_graphql:cvx.eth`, pinned `2026-12-09T04:49:43Z`):
  - `recent_proposals_checked`: `5` [E-5ee22410c24e]
  - `latest_proposal_votes`: `7` [E-5ee22410c24e]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 21.1% of gross TVL ($406341219.47) sits in excluded borrowed/staking/double-counted buckets ($85910531.31); net deduplicated TVL is $320430688.16 [E-5c2a7b8a1c72].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:CVXUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$37814.17) [E-6ff1996f5230].
