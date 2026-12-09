# Crux Forensic Dossier: 1inch Network (`1inch`)

- **Canonical Asset:** `eip155:1` / `0x111111111117dC0aa78b770fA6A738034120C302`
- **Category / Tier:** `dex_aggregator` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:59Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3A1INCHUSDT&tf=4h

## Verified Deterministic Receipts

- [E-462acdb6e750] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-462acdb6e750]
  - `is_upgradeable_proxy`: `false` [E-462acdb6e750]
  - `proxy_standard`: `none` [E-462acdb6e750]
  - `sourcify_verified`: `true` [E-462acdb6e750]
  - `etherscan_v2_verified`: `true` [E-462acdb6e750]
  - `source_verified_any`: `true` [E-462acdb6e750]
  - `live_decimals`: `18` [E-462acdb6e750]
  - `contract_name`: `OneInch` [E-462acdb6e750]
- [E-fcd9753eaf04] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:51Z`):
  - `gross_tvl_usd`: $1871440.13 [E-fcd9753eaf04]
  - `net_deduplicated_tvl_usd`: $1871440.13 [E-fcd9753eaf04]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-fcd9753eaf04]
  - `excluded_tvl_pct`: 0.0% [E-fcd9753eaf04]
- [E-122584465b7f] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-dd8a8c6613c2] `exit_liquidity_audit.py` (`binance_depth:1INCHUSDT`, pinned `2026-12-09T04:49:58Z`):
  - `mid_price_usd`: $0.0476 [E-dd8a8c6613c2]
  - `cex_depth_plus_minus_2pct_usd`: $39677.35 [E-dd8a8c6613c2]
  - `elr_probe_size_usd`: $250000 [E-dd8a8c6613c2]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-dd8a8c6613c2]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-dd8a8c6613c2]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-dd8a8c6613c2]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-dd8a8c6613c2]
- [E-cd13af4218c5] `github_governance_audit.py` (`github_commits:1inch/limit-order-protocol`, pinned `2026-12-09T04:49:58Z`):
  - `commits_90d_total`: `2` [E-cd13af4218c5]
  - `commits_90d_substantive`: `1` [E-cd13af4218c5]
  - `unique_core_authors_90d`: `1` [E-cd13af4218c5]
  - `commit_noise_pct`: 50.0% [E-cd13af4218c5]
- [E-21a4bf4e05a8] `github_governance_audit.py` (`snapshot_graphql:1inch.eth`, pinned `2026-12-09T04:49:58Z`):
  - `recent_proposals_checked`: `5` [E-21a4bf4e05a8]
  - `latest_proposal_votes`: `22` [E-21a4bf4e05a8]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:1INCHUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$39677.35) [E-dd8a8c6613c2].
