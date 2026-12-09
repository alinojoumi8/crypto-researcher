# Crux Forensic Dossier: Arbitrum (`arbitrum`)

- **Canonical Asset:** `eip155:42161` / `0x912CE59144191C1204E64559FE8253a0e49E6548`
- **Category / Tier:** `l2` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:50:38Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AARBUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Arbitrum's token contract is an EIP-1967 upgradeable proxy with verified source, while fee and exit-liquidity receipts are verified; governance/code velocity shows zero recent core commits. [E-14690104b36f] [E-41785f98323a] [E-36651c6d0473] [E-72a29f1c8e30]

### Verified Discrepancies & Risk Structure
- Upgradeable proxy: 0x912CE59144191C1204E64559FE8253a0e49E6548 delegates to implementation 0xd47D14a315394ddf063174f2286Ab4Eb7C507fa0 with admin 0xdb216562328215E010F819B5aBe947bad4ca961e; contract L2ArbitrumToken, sourcify exact_match, etherscan_v2 verified, block 529597499. [E-14690104b36f]
- Deduplicated economics: 24

## Verified Deterministic Receipts

- [E-14690104b36f] `evm_proxy_admin_audit.py` (`evm_jsonrpc:arbitrum-one-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `529597499:0xa69f0f78f1cc`):
  - `block_number`: `529597499` [E-14690104b36f]
  - `is_upgradeable_proxy`: `true` [E-14690104b36f]
  - `proxy_standard`: `eip1967` [E-14690104b36f]
  - `sourcify_verified`: `true` [E-14690104b36f]
  - `etherscan_v2_verified`: `true` [E-14690104b36f]
  - `source_verified_any`: `true` [E-14690104b36f]
  - `live_decimals`: `18` [E-14690104b36f]
  - `eip1967_implementation`: `0xd47D14a315394ddf063174f2286Ab4Eb7C507fa0` [E-14690104b36f]
  - `eip1967_admin`: `0xdb216562328215E010F819B5aBe947bad4ca961e` [E-14690104b36f]
  - `contract_name`: `L2ArbitrumToken` [E-14690104b36f]
- [E-0e7b74059431] `protocol_economics_audit.py` (`defillama_free:protocol`): [UNVERIFIED] — DefiLlama /protocol returned HTTP 400
- [E-41785f98323a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:50:24Z`):
  - `fees_24h_usd`: $14510.00 [E-41785f98323a]
  - `fees_30d_usd`: $481481.00 [E-41785f98323a]
  - `annualized_fees_usd`: $5777772.00 [E-41785f98323a]
- [E-36651c6d0473] `exit_liquidity_audit.py` (`binance_depth:ARBUSDT`, pinned `2026-12-02T23:50:30Z`):
  - `mid_price_usd`: $0.1162 [E-36651c6d0473]
  - `cex_depth_plus_minus_2pct_usd`: $353123.56 [E-36651c6d0473]
  - `elr_probe_size_usd`: $250000 [E-36651c6d0473]
  - `sell_impact_50k_bps`: 16.5 bps [E-36651c6d0473]
  - `sell_impact_250k_bps`: 93.2 bps [E-36651c6d0473]
  - `sell_impact_1m_bps`: 2036.2 bps [E-36651c6d0473]
  - `executable_liquidity_ratio_250k`: `0.9907` [E-36651c6d0473]
- [E-72a29f1c8e30] `github_governance_audit.py` (`github_commits:OffchainLabs/nitro`, pinned `2026-12-02T23:50:30Z`):
  - `commits_90d_total`: `0` [E-72a29f1c8e30]
  - `commits_90d_substantive`: `0` [E-72a29f1c8e30]
  - `unique_core_authors_90d`: `0` [E-72a29f1c8e30]
  - `commit_noise_pct`: 0.0% [E-72a29f1c8e30]
- [E-0267f18bee32] `github_governance_audit.py` (`snapshot_graphql:arbitrumfoundation.eth`, pinned `2026-12-02T23:50:30Z`):
  - `recent_proposals_checked`: `5` [E-0267f18bee32]
  - `latest_proposal_votes`: `832` [E-0267f18bee32]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x912CE59144191C1204E64559FE8253a0e49E6548 (eip1967) delegates to impl=0xd47D14a315394ddf063174f2286Ab4Eb7C507fa0 admin=0xdb216562328215E010F819B5aBe947bad4ca961e (sourcify=exact_match, etherscan_v2=verified, contract=L2ArbitrumToken) at block 529597499 [E-14690104b36f].
