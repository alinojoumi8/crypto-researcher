# Crux Forensic Dossier: SushiSwap (Multi-Cycle Governance Benchmark) (`sushi`)

- **Canonical Asset:** `eip155:1` / `0x6B3595068778DD592e39A122f4f5a5cF09C90fE2`
- **Category / Tier:** `dex` / `distressed_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:08Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ASUSHIUSDT&tf=4h

## Verified Deterministic Receipts

- [E-b383b1de2207] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590355:0x4a6ba74e349d`):
  - `block_number`: `26590355` [E-b383b1de2207]
  - `is_upgradeable_proxy`: `false` [E-b383b1de2207]
  - `proxy_standard`: `none` [E-b383b1de2207]
  - `sourcify_verified`: `true` [E-b383b1de2207]
  - `etherscan_v2_verified`: `true` [E-b383b1de2207]
  - `source_verified_any`: `true` [E-b383b1de2207]
  - `live_decimals`: `18` [E-b383b1de2207]
  - `contract_name`: `SushiToken` [E-b383b1de2207]
- [E-f8b0d49ec77a] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:06Z`):
  - `gross_tvl_usd`: $29351720.73 [E-f8b0d49ec77a]
  - `net_deduplicated_tvl_usd`: $25221439.56 [E-f8b0d49ec77a]
  - `excluded_double_or_borrowed_tvl_usd`: $4130281.16 [E-f8b0d49ec77a]
  - `excluded_tvl_pct`: 14.1% [E-f8b0d49ec77a]
- [E-0ffae69a0c13] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:06Z`):
  - `fees_24h_usd`: $1395.00 [E-0ffae69a0c13]
  - `fees_30d_usd`: $52824.00 [E-0ffae69a0c13]
  - `annualized_fees_usd`: $633888.00 [E-0ffae69a0c13]
- [E-698c25341e16] `exit_liquidity_audit.py` (`binance_depth:SUSHIUSDT`, pinned `2026-12-09T04:50:07Z`):
  - `mid_price_usd`: $0.1206 [E-698c25341e16]
  - `cex_depth_plus_minus_2pct_usd`: $16399.05 [E-698c25341e16]
  - `elr_probe_size_usd`: $250000 [E-698c25341e16]
  - `sell_impact_50k_bps`: 785.1 bps [E-698c25341e16]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-698c25341e16]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-698c25341e16]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-698c25341e16]
- [E-8130ad4c37a6] `github_governance_audit.py` (`github_commits:sushiswap/sushiswap`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/sushiswap/sushiswap/commits
- [E-d7bb28429d88] `github_governance_audit.py` (`snapshot_graphql:sushigov.eth`, pinned `2026-12-09T04:50:07Z`):
  - `recent_proposals_checked`: `5` [E-d7bb28429d88]
  - `latest_proposal_votes`: `5` [E-d7bb28429d88]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:SUSHIUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$16399.05) [E-698c25341e16].
