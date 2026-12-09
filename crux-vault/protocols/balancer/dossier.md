# Crux Forensic Dossier: Balancer (`balancer`)

- **Canonical Asset:** `eip155:1` / `0xba100000625a3754423978a60c9317c58a424e3D`
- **Category / Tier:** `dex` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:51Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ABALUSDT&tf=4h

## Verified Deterministic Receipts

- [E-b5ed0516e8eb] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-b5ed0516e8eb]
  - `is_upgradeable_proxy`: `false` [E-b5ed0516e8eb]
  - `proxy_standard`: `none` [E-b5ed0516e8eb]
  - `sourcify_verified`: `true` [E-b5ed0516e8eb]
  - `etherscan_v2_verified`: `true` [E-b5ed0516e8eb]
  - `source_verified_any`: `true` [E-b5ed0516e8eb]
  - `live_decimals`: `18` [E-b5ed0516e8eb]
  - `contract_name`: `BalancerGovernanceToken` [E-b5ed0516e8eb]
- [E-50988381bad9] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:40Z`):
  - `gross_tvl_usd`: $17980274.00 [E-50988381bad9]
  - `net_deduplicated_tvl_usd`: $17980274.00 [E-50988381bad9]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-50988381bad9]
  - `excluded_tvl_pct`: 0.0% [E-50988381bad9]
- [E-d72eda5ce148] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:40Z`):
  - `fees_24h_usd`: $1195.00 [E-d72eda5ce148]
  - `fees_30d_usd`: $51194.10 [E-d72eda5ce148]
  - `annualized_fees_usd`: $614329.20 [E-d72eda5ce148]
- [E-d34f7f7b8d1c] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-90e5f4739dee] `github_governance_audit.py` (`github_commits:balancer/balancer-v3-monorepo`, pinned `2026-12-09T04:49:50Z`):
  - `commits_90d_total`: `3` [E-90e5f4739dee]
  - `commits_90d_substantive`: `3` [E-90e5f4739dee]
  - `unique_core_authors_90d`: `2` [E-90e5f4739dee]
  - `commit_noise_pct`: 0.0% [E-90e5f4739dee]
- [E-f51c21dfbc3c] `github_governance_audit.py` (`snapshot_graphql:balancer.eth`, pinned `2026-12-09T04:49:50Z`):
  - `recent_proposals_checked`: `5` [E-f51c21dfbc3c]
  - `latest_proposal_votes`: `30` [E-f51c21dfbc3c]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
