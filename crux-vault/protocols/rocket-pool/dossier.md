# Crux Forensic Dossier: Rocket Pool (`rocket-pool`)

- **Canonical Asset:** `eip155:1` / `0xD33526068D116cE69F19A9ee46F0bd304F21A51f`
- **Category / Tier:** `liquid_staking` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:33Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ARPLUSDT&tf=4h

## Verified Deterministic Receipts

- [E-2ae4848dbbac] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-2ae4848dbbac]
  - `is_upgradeable_proxy`: `false` [E-2ae4848dbbac]
  - `proxy_standard`: `none` [E-2ae4848dbbac]
  - `sourcify_verified`: `true` [E-2ae4848dbbac]
  - `etherscan_v2_verified`: `true` [E-2ae4848dbbac]
  - `source_verified_any`: `true` [E-2ae4848dbbac]
  - `live_decimals`: `18` [E-2ae4848dbbac]
  - `contract_name`: `RocketTokenRPL` [E-2ae4848dbbac]
- [E-3170472eb326] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:31Z`):
  - `gross_tvl_usd`: $692287477.20 [E-3170472eb326]
  - `net_deduplicated_tvl_usd`: $674211147.33 [E-3170472eb326]
  - `excluded_double_or_borrowed_tvl_usd`: $18076329.87 [E-3170472eb326]
  - `excluded_tvl_pct`: 2.6% [E-3170472eb326]
- [E-7be429e35f6f] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:31Z`):
  - `fees_24h_usd`: $52149.00 [E-7be429e35f6f]
  - `fees_30d_usd`: $2448954.00 [E-7be429e35f6f]
  - `annualized_fees_usd`: $29387448.00 [E-7be429e35f6f]
- [E-9e04bd7af1d4] `exit_liquidity_audit.py` (`binance_depth:RPLUSDT`, pinned `2026-12-09T04:49:33Z`):
  - `mid_price_usd`: $1.0830 [E-9e04bd7af1d4]
  - `cex_depth_plus_minus_2pct_usd`: $31946.61 [E-9e04bd7af1d4]
  - `elr_probe_size_usd`: $250000 [E-9e04bd7af1d4]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-9e04bd7af1d4]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-9e04bd7af1d4]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-9e04bd7af1d4]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-9e04bd7af1d4]
- [E-ad805466051c] `github_governance_audit.py` (`github_commits:rocket-pool/rocketpool`, pinned `2026-12-09T04:49:33Z`):
  - `commits_90d_total`: `0` [E-ad805466051c]
  - `commits_90d_substantive`: `0` [E-ad805466051c]
  - `unique_core_authors_90d`: `0` [E-ad805466051c]
  - `commit_noise_pct`: 0.0% [E-ad805466051c]
- [E-3141da07984f] `github_governance_audit.py` (`snapshot_graphql:rocketpool-dao.eth`, pinned `2026-12-09T04:49:33Z`):
  - `recent_proposals_checked`: `5` [E-3141da07984f]
  - `latest_proposal_votes`: `32` [E-3141da07984f]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:RPLUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$31946.61) [E-9e04bd7af1d4].
