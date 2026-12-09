# Crux Forensic Dossier: Optimism (`optimism`)

- **Canonical Asset:** `eip155:10` / `0x4200000000000000000000000000000000000042`
- **Category / Tier:** `l2` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:45Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AOPUSDT&tf=4h

## Verified Deterministic Receipts

- [E-a4a2a7843433] `evm_proxy_admin_audit.py` (`evm_jsonrpc:optimism-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `160596512:0xc4da636bcb1f`):
  - `block_number`: `160596512` [E-a4a2a7843433]
  - `is_upgradeable_proxy`: `false` [E-a4a2a7843433]
  - `proxy_standard`: `none` [E-a4a2a7843433]
  - `sourcify_verified`: `true` [E-a4a2a7843433]
  - `etherscan_v2_verified`: `true` [E-a4a2a7843433]
  - `source_verified_any`: `true` [E-a4a2a7843433]
  - `live_decimals`: `18` [E-a4a2a7843433]
  - `contract_name`: `GovernanceToken` [E-a4a2a7843433]
- [E-9cfc7ad9260f] `protocol_economics_audit.py` (`defillama_free:protocol`): [UNVERIFIED] — DefiLlama /protocol returned HTTP 400
- [E-9cd4e35728eb] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-3a24c8b99089] `exit_liquidity_audit.py` (`binance_depth:OPUSDT`, pinned `2026-12-09T04:49:44Z`):
  - `mid_price_usd`: $0.0626 [E-3a24c8b99089]
  - `cex_depth_plus_minus_2pct_usd`: $504789.84 [E-3a24c8b99089]
  - `elr_probe_size_usd`: $250000 [E-3a24c8b99089]
  - `sell_impact_50k_bps`: 32.2 bps [E-3a24c8b99089]
  - `sell_impact_250k_bps`: 120.3 bps [E-3a24c8b99089]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-3a24c8b99089]
  - `executable_liquidity_ratio_250k`: `0.9880` [E-3a24c8b99089]
- [E-664c65577198] `github_governance_audit.py` (`github_commits:ethereum-optimism/optimism`, pinned `2026-12-09T04:49:44Z`):
  - `commits_90d_total`: `100` [E-664c65577198]
  - `commits_90d_substantive`: `84` [E-664c65577198]
  - `unique_core_authors_90d`: `24` [E-664c65577198]
  - `commit_noise_pct`: 16.0% [E-664c65577198]
- [E-1255863b0e9f] `github_governance_audit.py` (`snapshot_graphql:opcollective.eth`, pinned `2026-12-09T04:49:44Z`):
  - `recent_proposals_checked`: `5` [E-1255863b0e9f]
  - `latest_proposal_votes`: `62245` [E-1255863b0e9f]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
