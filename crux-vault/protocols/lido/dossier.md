# Crux Forensic Dossier: Lido (`lido`)

- **Canonical Asset:** `eip155:1` / `0x5A98FcBEA516Cf06857215779Fd812CA3beF1B32`
- **Category / Tier:** `liquid_staking` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:50:01Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ALDOUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Lido's core contract is AppProxyUpgradeable with is_upgradeable_proxy=false and proxy_standard=none, source-verified via Sourcify and Etherscan [E-9eca949d452a]. Deduplicated TVL equals gross TVL at $15969077658.75 with excluded_tvl_pct 0.0 [E-979674807c3e]. Fees: 24h $1129391.00, 30d $39230222.00, annualized $470762664.00 [E-42a988e44d3d].

### Verified Discrepancies & Risk Structure
Exit-liquidity contradiction: mid_price_usd $0.2354, ±2% depth $165532.26, sell impact 50k = 18.5 bps, while 250k and 1m are BOOK_EXHAUSTED with ELR 250k = 0.0000 [E-e5da129950a1]. Code velocity: 43 commits over 90d, 23 substantive, 4 unique authors, commit_noise_pct 46.5 [E-47414b2785d3]. Governance: 5 recent proposals checked, latest proposal votes 42 [E-39f48f36725a].

### Key Monitoring Crux
Watch whether 250k-scale exits stay BOOK_EXHAUSTED against $165532.26 depth [E-e5da129950a1], and whether 46.5% commit noise [E-47414b2785d3] alongside only 42 latest votes [E-39f48f36725a] sustains governance throughput.

## Verified Deterministic Receipts

- [E-9eca949d452a] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545831:0x90dfd28edf98`):
  - `block_number`: `26545831` [E-9eca949d452a]
  - `is_upgradeable_proxy`: `false` [E-9eca949d452a]
  - `proxy_standard`: `none` [E-9eca949d452a]
  - `sourcify_verified`: `true` [E-9eca949d452a]
  - `etherscan_v2_verified`: `true` [E-9eca949d452a]
  - `source_verified_any`: `true` [E-9eca949d452a]
  - `live_decimals`: `18` [E-9eca949d452a]
  - `contract_name`: `AppProxyUpgradeable` [E-9eca949d452a]
- [E-979674807c3e] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:49:52Z`):
  - `gross_tvl_usd`: $15969077658.75 [E-979674807c3e]
  - `net_deduplicated_tvl_usd`: $15969077658.75 [E-979674807c3e]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-979674807c3e]
  - `excluded_tvl_pct`: 0.0% [E-979674807c3e]
- [E-42a988e44d3d] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:49:52Z`):
  - `fees_24h_usd`: $1129391.00 [E-42a988e44d3d]
  - `fees_30d_usd`: $39230222.00 [E-42a988e44d3d]
  - `annualized_fees_usd`: $470762664.00 [E-42a988e44d3d]
- [E-e5da129950a1] `exit_liquidity_audit.py` (`binance_depth:LDOUSDT`, pinned `2026-12-02T23:49:52Z`):
  - `mid_price_usd`: $0.2354 [E-e5da129950a1]
  - `cex_depth_plus_minus_2pct_usd`: $165532.26 [E-e5da129950a1]
  - `elr_probe_size_usd`: $250000 [E-e5da129950a1]
  - `sell_impact_50k_bps`: 18.5 bps [E-e5da129950a1]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-e5da129950a1]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-e5da129950a1]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-e5da129950a1]
- [E-47414b2785d3] `github_governance_audit.py` (`github_commits:lidofinance/core`, pinned `2026-12-02T23:49:52Z`):
  - `commits_90d_total`: `43` [E-47414b2785d3]
  - `commits_90d_substantive`: `23` [E-47414b2785d3]
  - `unique_core_authors_90d`: `4` [E-47414b2785d3]
  - `commit_noise_pct`: 46.5% [E-47414b2785d3]
- [E-39f48f36725a] `github_governance_audit.py` (`snapshot_graphql:lido-snapshot.eth`, pinned `2026-12-02T23:49:52Z`):
  - `recent_proposals_checked`: `5` [E-39f48f36725a]
  - `latest_proposal_votes`: `42` [E-39f48f36725a]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:LDOUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$165532.26) [E-e5da129950a1].
