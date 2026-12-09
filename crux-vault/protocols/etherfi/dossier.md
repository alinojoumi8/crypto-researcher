# Crux Forensic Dossier: ether.fi (`etherfi`)

- **Canonical Asset:** `eip155:1` / `0xFe0c30065B384F05761f15d0CC899D4F9F9Cc0eB`
- **Category / Tier:** `restaking` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:34Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AETHFIUSDT&tf=4h

## Verified Deterministic Receipts

- [E-23d0d9e1d0e9] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-23d0d9e1d0e9]
  - `is_upgradeable_proxy`: `false` [E-23d0d9e1d0e9]
  - `proxy_standard`: `none` [E-23d0d9e1d0e9]
  - `sourcify_verified`: `true` [E-23d0d9e1d0e9]
  - `etherscan_v2_verified`: `false` [E-23d0d9e1d0e9]
  - `source_verified_any`: `true` [E-23d0d9e1d0e9]
  - `live_decimals`: `18` [E-23d0d9e1d0e9]
- [E-1120061af6a6] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:31Z`):
  - `gross_tvl_usd`: $3336173427.31 [E-1120061af6a6]
  - `net_deduplicated_tvl_usd`: $3134629220.31 [E-1120061af6a6]
  - `excluded_double_or_borrowed_tvl_usd`: $201544207.00 [E-1120061af6a6]
  - `excluded_tvl_pct`: 6.0% [E-1120061af6a6]
- [E-3abe2d5ab758] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:31Z`):
  - `fees_24h_usd`: $343453.00 [E-3abe2d5ab758]
  - `fees_30d_usd`: $12579626.00 [E-3abe2d5ab758]
  - `annualized_fees_usd`: $150955512.00 [E-3abe2d5ab758]
- [E-70225caddfe9] `exit_liquidity_audit.py` (`binance_depth:ETHFIUSDT`, pinned `2026-12-09T04:49:33Z`):
  - `mid_price_usd`: $0.3606 [E-70225caddfe9]
  - `cex_depth_plus_minus_2pct_usd`: $112075.03 [E-70225caddfe9]
  - `elr_probe_size_usd`: $250000 [E-70225caddfe9]
  - `sell_impact_50k_bps`: 82.2 bps [E-70225caddfe9]
  - `sell_impact_250k_bps`: 1483.1 bps [E-70225caddfe9]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-70225caddfe9]
  - `executable_liquidity_ratio_250k`: `0.8517` [E-70225caddfe9]
- [E-87271846de80] `github_governance_audit.py` (`github_commits:etherfi-protocol/smart-contracts`, pinned `2026-12-09T04:49:33Z`):
  - `commits_90d_total`: `12` [E-87271846de80]
  - `commits_90d_substantive`: `2` [E-87271846de80]
  - `unique_core_authors_90d`: `1` [E-87271846de80]
  - `commit_noise_pct`: 83.3% [E-87271846de80]
- [E-b16f01976b6c] `github_governance_audit.py` (`snapshot_graphql:etherfi-dao.eth`, pinned `2026-12-09T04:49:33Z`):
  - `recent_proposals_checked`: `5` [E-b16f01976b6c]
  - `latest_proposal_votes`: `80` [E-b16f01976b6c]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:ETHFIUSDT: $250K sell impact is 1483.1 bps (ELR=0.8517, +-2% depth=$112075.03) [E-70225caddfe9].
- **WARN (MEDIUM)** `github_gov`: 83.3% of 90d commits in etherfi-protocol/smart-contracts were bot/merge/docs noise (2/12 substantive across 1 authors) [E-87271846de80].
