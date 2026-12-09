# Crux Forensic Dossier: Fluid (Instadapp) (`fluid-instadapp`)

- **Canonical Asset:** `eip155:1` / `0x6f40d4A6237C257fff2dB00FA0510DeEECd303eb`
- **Category / Tier:** `lending` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:49Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AFLUIDUSDT&tf=4h

## Verified Deterministic Receipts

- [E-e401c672d999] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-e401c672d999]
  - `is_upgradeable_proxy`: `false` [E-e401c672d999]
  - `proxy_standard`: `none` [E-e401c672d999]
  - `sourcify_verified`: `true` [E-e401c672d999]
  - `etherscan_v2_verified`: `true` [E-e401c672d999]
  - `source_verified_any`: `true` [E-e401c672d999]
  - `live_decimals`: `18` [E-e401c672d999]
  - `contract_name`: `InstaToken` [E-e401c672d999]
- [E-20e3361d805f] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:46Z`):
  - `gross_tvl_usd`: $1516351679.00 [E-20e3361d805f]
  - `net_deduplicated_tvl_usd`: $633997442.00 [E-20e3361d805f]
  - `excluded_double_or_borrowed_tvl_usd`: $882354237.00 [E-20e3361d805f]
  - `excluded_tvl_pct`: 58.2% [E-20e3361d805f]
- [E-67e3e012c0cf] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:46Z`):
  - `fees_24h_usd`: $46572.00 [E-67e3e012c0cf]
  - `fees_30d_usd`: $3806846.00 [E-67e3e012c0cf]
  - `annualized_fees_usd`: $45682152.00 [E-67e3e012c0cf]
- [E-0b7f7074be67] `exit_liquidity_audit.py` (`binance_depth:FLUIDUSDT`): [UNVERIFIED] — Binance depth returned HTTP 400 for FLUIDUSDT
- [E-8cc3068ba5ef] `github_governance_audit.py` (`github_commits:Instadapp/fluid-contracts-public`, pinned `2026-12-09T04:49:48Z`):
  - `commits_90d_total`: `1` [E-8cc3068ba5ef]
  - `commits_90d_substantive`: `0` [E-8cc3068ba5ef]
  - `unique_core_authors_90d`: `0` [E-8cc3068ba5ef]
  - `commit_noise_pct`: 100.0% [E-8cc3068ba5ef]
- [E-d5c0f14bddbc] `github_governance_audit.py` (`snapshot_graphql:instadapp-gov.eth`, pinned `2026-12-09T04:49:48Z`):
  - `recent_proposals_checked`: `5` [E-d5c0f14bddbc]
  - `latest_proposal_votes`: `8` [E-d5c0f14bddbc]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 58.2% of gross TVL ($1516351679.00) sits in excluded borrowed/staking/double-counted buckets ($882354237.00); net deduplicated TVL is $633997442.00 [E-20e3361d805f].
- **WARN (MEDIUM)** `github_gov`: 100.0% of 90d commits in Instadapp/fluid-contracts-public were bot/merge/docs noise (0/1 substantive across 0 authors) [E-8cc3068ba5ef].
