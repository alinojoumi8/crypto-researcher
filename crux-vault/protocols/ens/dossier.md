# Crux Forensic Dossier: Ethereum Name Service (`ens`)

- **Canonical Asset:** `eip155:1` / `0xC18360217D8F7Ab5e7c516566761Ea12Ce7F9D72`
- **Category / Tier:** `identity_infra` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:55Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AENSUSDT&tf=4h

## Verified Deterministic Receipts

- [E-64e8028ef994] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-64e8028ef994]
  - `is_upgradeable_proxy`: `false` [E-64e8028ef994]
  - `proxy_standard`: `none` [E-64e8028ef994]
  - `sourcify_verified`: `true` [E-64e8028ef994]
  - `etherscan_v2_verified`: `true` [E-64e8028ef994]
  - `source_verified_any`: `true` [E-64e8028ef994]
  - `live_decimals`: `18` [E-64e8028ef994]
  - `contract_name`: `ENSToken` [E-64e8028ef994]
- [E-02a8b2d004cd] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:52Z`):
  - `gross_tvl_usd`: $0.00 [E-02a8b2d004cd]
  - `net_deduplicated_tvl_usd`: $0.00 [E-02a8b2d004cd]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-02a8b2d004cd]
  - `excluded_tvl_pct`: 0.0% [E-02a8b2d004cd]
- [E-b464b8929e3a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:52Z`):
  - `fees_24h_usd`: $7124.00 [E-b464b8929e3a]
  - `fees_30d_usd`: $260633.00 [E-b464b8929e3a]
  - `annualized_fees_usd`: $3127596.00 [E-b464b8929e3a]
- [E-781325bdbf3f] `exit_liquidity_audit.py` (`binance_depth:ENSUSDT`, pinned `2026-12-09T04:49:54Z`):
  - `mid_price_usd`: $2.8050 [E-781325bdbf3f]
  - `cex_depth_plus_minus_2pct_usd`: $84891.63 [E-781325bdbf3f]
  - `elr_probe_size_usd`: $250000 [E-781325bdbf3f]
  - `sell_impact_50k_bps`: 94.5 bps [E-781325bdbf3f]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-781325bdbf3f]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-781325bdbf3f]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-781325bdbf3f]
- [E-c9418a82e60a] `github_governance_audit.py` (`github_commits:ensdomains/ens-contracts`, pinned `2026-12-09T04:49:54Z`):
  - `commits_90d_total`: `14` [E-c9418a82e60a]
  - `commits_90d_substantive`: `12` [E-c9418a82e60a]
  - `unique_core_authors_90d`: `3` [E-c9418a82e60a]
  - `commit_noise_pct`: 14.3% [E-c9418a82e60a]
- [E-889cc3c5199d] `github_governance_audit.py` (`snapshot_graphql:ens.eth`, pinned `2026-12-09T04:49:54Z`):
  - `recent_proposals_checked`: `5` [E-889cc3c5199d]
  - `latest_proposal_votes`: `38` [E-889cc3c5199d]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:ENSUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$84891.63) [E-781325bdbf3f].
