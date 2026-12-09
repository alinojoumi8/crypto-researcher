# Crux Forensic Dossier: Frax Finance (FXS) (`frax`)

- **Canonical Asset:** `eip155:1` / `0x3432B6A60D23Ca0dFCa7761B7ab56459D9C964D0`
- **Category / Tier:** `stablecoin_defi` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:44Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AFXSUSDT&tf=4h

## Verified Deterministic Receipts

- [E-1576181ca24a] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-1576181ca24a]
  - `is_upgradeable_proxy`: `false` [E-1576181ca24a]
  - `proxy_standard`: `none` [E-1576181ca24a]
  - `sourcify_verified`: `true` [E-1576181ca24a]
  - `etherscan_v2_verified`: `true` [E-1576181ca24a]
  - `source_verified_any`: `true` [E-1576181ca24a]
  - `live_decimals`: `18` [E-1576181ca24a]
  - `contract_name`: `FRAXShares` [E-1576181ca24a]
- [E-a2d88afcf5fa] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:40Z`):
  - `gross_tvl_usd`: $22881934.47 [E-a2d88afcf5fa]
  - `net_deduplicated_tvl_usd`: $18020863.85 [E-a2d88afcf5fa]
  - `excluded_double_or_borrowed_tvl_usd`: $4861070.62 [E-a2d88afcf5fa]
  - `excluded_tvl_pct`: 21.2% [E-a2d88afcf5fa]
- [E-31f3deba3246] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:40Z`):
  - `fees_24h_usd`: $175.00 [E-31f3deba3246]
  - `fees_30d_usd`: $25164.23 [E-31f3deba3246]
  - `annualized_fees_usd`: $301970.76 [E-31f3deba3246]
- [E-a7479ebc2bd4] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-c27c6745696b] `github_governance_audit.py` (`github_commits:FraxFinance/frax-solidity`, pinned `2026-12-09T04:49:43Z`):
  - `commits_90d_total`: `3` [E-c27c6745696b]
  - `commits_90d_substantive`: `3` [E-c27c6745696b]
  - `unique_core_authors_90d`: `1` [E-c27c6745696b]
  - `commit_noise_pct`: 0.0% [E-c27c6745696b]
- [E-c72efc6e797c] `github_governance_audit.py` (`snapshot_graphql:frax.eth`, pinned `2026-12-09T04:49:43Z`):
  - `recent_proposals_checked`: `5` [E-c72efc6e797c]
  - `latest_proposal_votes`: `6` [E-c72efc6e797c]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 21.2% of gross TVL ($22881934.47) sits in excluded borrowed/staking/double-counted buckets ($4861070.62); net deduplicated TVL is $18020863.85 [E-a2d88afcf5fa].
