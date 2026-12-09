# Crux Forensic Dossier: Yearn Finance (`yearn`)

- **Canonical Asset:** `eip155:1` / `0x0bc529c00C6401aEF6D220BE8C6Ea1667F6Ad93e`
- **Category / Tier:** `yield` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:43Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AYFIUSDT&tf=4h

## Verified Deterministic Receipts

- [E-3857d1a25b32] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-3857d1a25b32]
  - `is_upgradeable_proxy`: `false` [E-3857d1a25b32]
  - `proxy_standard`: `none` [E-3857d1a25b32]
  - `sourcify_verified`: `true` [E-3857d1a25b32]
  - `etherscan_v2_verified`: `true` [E-3857d1a25b32]
  - `source_verified_any`: `true` [E-3857d1a25b32]
  - `live_decimals`: `18` [E-3857d1a25b32]
  - `contract_name`: `YFI` [E-3857d1a25b32]
- [E-7a82ca2449b6] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:38Z`):
  - `gross_tvl_usd`: $123771474.10 [E-7a82ca2449b6]
  - `net_deduplicated_tvl_usd`: $123771474.10 [E-7a82ca2449b6]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-7a82ca2449b6]
  - `excluded_tvl_pct`: 0.0% [E-7a82ca2449b6]
- [E-1afe543acdba] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:38Z`):
  - `fees_24h_usd`: $26298.00 [E-1afe543acdba]
  - `fees_30d_usd`: $830364.00 [E-1afe543acdba]
  - `annualized_fees_usd`: $9964368.00 [E-1afe543acdba]
- [E-e88e7a9c64d2] `exit_liquidity_audit.py` (`binance_depth:YFIUSDT`, pinned `2026-12-09T04:49:42Z`):
  - `mid_price_usd`: $1412.0000 [E-e88e7a9c64d2]
  - `cex_depth_plus_minus_2pct_usd`: $21054.48 [E-e88e7a9c64d2]
  - `elr_probe_size_usd`: $250000 [E-e88e7a9c64d2]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-e88e7a9c64d2]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-e88e7a9c64d2]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-e88e7a9c64d2]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-e88e7a9c64d2]
- [E-db71b45ceaf4] `github_governance_audit.py` (`github_commits:yearn/yearn-vaults-v3`, pinned `2026-12-09T04:49:43Z`):
  - `commits_90d_total`: `2` [E-db71b45ceaf4]
  - `commits_90d_substantive`: `2` [E-db71b45ceaf4]
  - `unique_core_authors_90d`: `1` [E-db71b45ceaf4]
  - `commit_noise_pct`: 0.0% [E-db71b45ceaf4]
- [E-3004e5192efb] `github_governance_audit.py` (`snapshot_graphql:veyfi.eth`, pinned `2026-12-09T04:49:43Z`):
  - `recent_proposals_checked`: `5` [E-3004e5192efb]
  - `latest_proposal_votes`: `12` [E-3004e5192efb]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:YFIUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$21054.48) [E-e88e7a9c64d2].
