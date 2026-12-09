# Crux Forensic Dossier: CoW Protocol (`cow-protocol`)

- **Canonical Asset:** `eip155:1` / `0xDEf1CA1fb7FBcDC777520aa7f396b4E015F497aB`
- **Category / Tier:** `dex_aggregator` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:53Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ACOWUSDT&tf=4h

## Verified Deterministic Receipts

- [E-6a89b26540af] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-6a89b26540af]
  - `is_upgradeable_proxy`: `false` [E-6a89b26540af]
  - `proxy_standard`: `none` [E-6a89b26540af]
  - `sourcify_verified`: `true` [E-6a89b26540af]
  - `etherscan_v2_verified`: `true` [E-6a89b26540af]
  - `source_verified_any`: `true` [E-6a89b26540af]
  - `live_decimals`: `18` [E-6a89b26540af]
  - `contract_name`: `CowProtocolToken` [E-6a89b26540af]
- [E-e8cfe6b75d95] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:50Z`):
  - `gross_tvl_usd`: $0.00 [E-e8cfe6b75d95]
  - `net_deduplicated_tvl_usd`: $0.00 [E-e8cfe6b75d95]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-e8cfe6b75d95]
  - `excluded_tvl_pct`: 0.0% [E-e8cfe6b75d95]
- [E-94c98953e6ed] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:50Z`):
  - `fees_24h_usd`: $77276.00 [E-94c98953e6ed]
  - `fees_30d_usd`: $4964339.00 [E-94c98953e6ed]
  - `annualized_fees_usd`: $59572068.00 [E-94c98953e6ed]
- [E-947fd16e07f3] `exit_liquidity_audit.py` (`binance_depth:COWUSDT`, pinned `2026-12-09T04:49:51Z`):
  - `mid_price_usd`: $0.0826 [E-947fd16e07f3]
  - `cex_depth_plus_minus_2pct_usd`: $64525.39 [E-947fd16e07f3]
  - `elr_probe_size_usd`: $250000 [E-947fd16e07f3]
  - `sell_impact_50k_bps`: 150.8 bps [E-947fd16e07f3]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-947fd16e07f3]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-947fd16e07f3]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-947fd16e07f3]
- [E-6bba4bd87551] `github_governance_audit.py` (`github_commits:cowprotocol/services`, pinned `2026-12-09T04:49:52Z`):
  - `commits_90d_total`: `100` [E-6bba4bd87551]
  - `commits_90d_substantive`: `95` [E-6bba4bd87551]
  - `unique_core_authors_90d`: `11` [E-6bba4bd87551]
  - `commit_noise_pct`: 5.0% [E-6bba4bd87551]
- [E-32229900f5af] `github_governance_audit.py` (`snapshot_graphql:cow.eth`, pinned `2026-12-09T04:49:52Z`):
  - `recent_proposals_checked`: `5` [E-32229900f5af]
  - `latest_proposal_votes`: `17` [E-32229900f5af]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:COWUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$64525.39) [E-947fd16e07f3].
