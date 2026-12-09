# Crux Forensic Dossier: Curve DAO (`curve`)

- **Canonical Asset:** `eip155:1` / `0xD533a949740bb3306d119CC777fa900bA034cd52`
- **Category / Tier:** `dex` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:53:11Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ACRVUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
- [UNVERIFIED] Automated LLM synthesis was blocked by Universal Gate D2 after 2 attempts (1 citation/numeric violations). Rely strictly on the verified receipts above ([E-6d2b99646b41], [E-4daf635d3537], [E-5d021dc0b026]).

## Verified Deterministic Receipts

- [E-6d2b99646b41] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545847:0x6abdc22a61c5`):
  - `block_number`: `26545847` [E-6d2b99646b41]
  - `is_upgradeable_proxy`: `false` [E-6d2b99646b41]
  - `proxy_standard`: `none` [E-6d2b99646b41]
  - `sourcify_verified`: `true` [E-6d2b99646b41]
  - `etherscan_v2_verified`: `true` [E-6d2b99646b41]
  - `source_verified_any`: `true` [E-6d2b99646b41]
  - `live_decimals`: `18` [E-6d2b99646b41]
  - `contract_name`: `Vyper_contract` [E-6d2b99646b41]
- [E-4daf635d3537] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:53:01Z`):
  - `gross_tvl_usd`: $1271089704.53 [E-4daf635d3537]
  - `net_deduplicated_tvl_usd`: $984514071.24 [E-4daf635d3537]
  - `excluded_double_or_borrowed_tvl_usd`: $286575633.28 [E-4daf635d3537]
  - `excluded_tvl_pct`: 22.5% [E-4daf635d3537]
- [E-5d021dc0b026] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:53:01Z`):
  - `fees_24h_usd`: $64800.00 [E-5d021dc0b026]
  - `fees_30d_usd`: $4136837.00 [E-5d021dc0b026]
  - `annualized_fees_usd`: $49642044.00 [E-5d021dc0b026]
- [E-406dd982c0b2] `exit_liquidity_audit.py` (`binance_depth:CRVUSDT`, pinned `2026-12-02T23:53:04Z`):
  - `mid_price_usd`: $0.1700 [E-406dd982c0b2]
  - `cex_depth_plus_minus_2pct_usd`: $251526.93 [E-406dd982c0b2]
  - `elr_probe_size_usd`: $250000 [E-406dd982c0b2]
  - `sell_impact_50k_bps`: 22.6 bps [E-406dd982c0b2]
  - `sell_impact_250k_bps`: 586.2 bps [E-406dd982c0b2]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-406dd982c0b2]
  - `executable_liquidity_ratio_250k`: `0.9414` [E-406dd982c0b2]
- [E-cf8e9fbf27e3] `github_governance_audit.py` (`github_commits:curvefi/curve-contract`, pinned `2026-12-02T23:53:04Z`):
  - `commits_90d_total`: `0` [E-cf8e9fbf27e3]
  - `commits_90d_substantive`: `0` [E-cf8e9fbf27e3]
  - `unique_core_authors_90d`: `0` [E-cf8e9fbf27e3]
  - `commit_noise_pct`: 0.0% [E-cf8e9fbf27e3]
- [E-8fcdec448781] `github_governance_audit.py` (`snapshot_graphql:curve.eth`, pinned `2026-12-02T23:53:04Z`):
  - `recent_proposals_checked`: `5` [E-8fcdec448781]
  - `latest_proposal_votes`: `90` [E-8fcdec448781]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 22.5% of gross TVL ($1271089704.53) sits in excluded borrowed/staking/double-counted buckets ($286575633.28); net deduplicated TVL is $984514071.24 [E-4daf635d3537].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:CRVUSDT: $250K sell impact is 586.2 bps (ELR=0.9414, +-2% depth=$251526.93) [E-406dd982c0b2].
