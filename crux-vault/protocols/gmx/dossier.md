# Crux Forensic Dossier: GMX (`gmx`)

- **Canonical Asset:** `eip155:42161` / `0xfc5A1A6EB076a2C7aD06eD22C90d7E710E35ad0a`
- **Category / Tier:** `perp_dex` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:40Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AGMXUSDT&tf=4h

## Verified Deterministic Receipts

- [E-29d7d7740cc9] `evm_proxy_admin_audit.py` (`evm_jsonrpc:arbitrum-one-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `531624866:0x94148dfe7fa2`):
  - `block_number`: `531624866` [E-29d7d7740cc9]
  - `is_upgradeable_proxy`: `false` [E-29d7d7740cc9]
  - `proxy_standard`: `none` [E-29d7d7740cc9]
  - `sourcify_verified`: `true` [E-29d7d7740cc9]
  - `etherscan_v2_verified`: `true` [E-29d7d7740cc9]
  - `source_verified_any`: `true` [E-29d7d7740cc9]
  - `live_decimals`: `18` [E-29d7d7740cc9]
  - `contract_name`: `GMX` [E-29d7d7740cc9]
- [E-40ad1203b50e] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:35Z`):
  - `gross_tvl_usd`: $235520552.00 [E-40ad1203b50e]
  - `net_deduplicated_tvl_usd`: $161322148.00 [E-40ad1203b50e]
  - `excluded_double_or_borrowed_tvl_usd`: $74198404.00 [E-40ad1203b50e]
  - `excluded_tvl_pct`: 31.5% [E-40ad1203b50e]
- [E-dda7bb26ec5b] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:35Z`):
  - `fees_24h_usd`: $94244.00 [E-dda7bb26ec5b]
  - `fees_30d_usd`: $3884700.00 [E-dda7bb26ec5b]
  - `annualized_fees_usd`: $46616400.00 [E-dda7bb26ec5b]
- [E-5615d8679122] `exit_liquidity_audit.py` (`binance_depth:GMXUSDT`, pinned `2026-12-09T04:49:39Z`):
  - `mid_price_usd`: $7.0150 [E-5615d8679122]
  - `cex_depth_plus_minus_2pct_usd`: $32666.09 [E-5615d8679122]
  - `elr_probe_size_usd`: $250000 [E-5615d8679122]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-5615d8679122]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-5615d8679122]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-5615d8679122]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-5615d8679122]
- [E-af9c9406c45d] `github_governance_audit.py` (`github_commits:gmx-io/gmx-synthetics`, pinned `2026-12-09T04:49:39Z`):
  - `commits_90d_total`: `0` [E-af9c9406c45d]
  - `commits_90d_substantive`: `0` [E-af9c9406c45d]
  - `unique_core_authors_90d`: `0` [E-af9c9406c45d]
  - `commit_noise_pct`: 0.0% [E-af9c9406c45d]
- [E-2ce8dfb699d0] `github_governance_audit.py` (`snapshot_graphql:gmx.eth`, pinned `2026-12-09T04:49:39Z`):
  - `recent_proposals_checked`: `5` [E-2ce8dfb699d0]
  - `latest_proposal_votes`: `68` [E-2ce8dfb699d0]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 31.5% of gross TVL ($235520552.00) sits in excluded borrowed/staking/double-counted buckets ($74198404.00); net deduplicated TVL is $161322148.00 [E-40ad1203b50e].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:GMXUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$32666.09) [E-5615d8679122].
