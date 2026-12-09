# Crux Forensic Dossier: Aave (`aave`)

- **Canonical Asset:** `eip155:1` / `0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9`
- **Category / Tier:** `lending` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:49:42Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AAAVEUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Aave's core pool at 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 is an EIP-1967 upgradeable proxy delegating to implementation 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb, source-verified on Sourcify and Etherscan v2 at block 26545829 [E-50be2ebe3738]. Gross TVL of $38606559469.00 reduces to $15841206781.00 net after excluding $22765352688.00, a 59.0% exclusion [E-a28353cb1541]. Annualized fees are $524144184.00 [E-f9587ddb096c].

### Verified Discrepancies & Risk Structure
- Control plane: upgradeable proxy, admin reported as none, implementation 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb [E-50be2ebe3738].
- Deduplicated economics: 59.0% of gross TVL sits in borrowed/double-counted buckets [E-a28353cb1541].
- Exit liquidity: mid $94.5200, ±2% CEX depth $429700.11, 250k sell impact 40.0 bps, 1m impact BOOK_EXHAUSTED, ELR 0.9960 [E-b31f32b339e9].
- Velocity: 1 commit in 90d, 1 substantive, 1 author, 0.0% noise [E-33a6e796147c]; 0 proposals checked, 0 votes [E-b074253d06dd].

### Key Monitoring Crux
Watch proxy implementation changes and whether the 59.0% excluded TVL bucket shifts [E-a28353cb1541]; thin 1m exit depth versus $429700.11 ±2% depth [E-b31f32b339e9]; near-zero governance and code throughput [E-33a6e796147c][E-b074253d06dd].

## Verified Deterministic Receipts

- [E-50be2ebe3738] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545829:0x1f06a6ad6c57`):
  - `block_number`: `26545829` [E-50be2ebe3738]
  - `is_upgradeable_proxy`: `true` [E-50be2ebe3738]
  - `proxy_standard`: `eip1967` [E-50be2ebe3738]
  - `sourcify_verified`: `true` [E-50be2ebe3738]
  - `etherscan_v2_verified`: `true` [E-50be2ebe3738]
  - `source_verified_any`: `true` [E-50be2ebe3738]
  - `live_decimals`: `18` [E-50be2ebe3738]
  - `eip1967_implementation`: `0x4295Fe69b3e978Eb511e4558B4407AD871612fCb` [E-50be2ebe3738]
  - `contract_name`: `PoolInstance` [E-50be2ebe3738]
- [E-a28353cb1541] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:49:34Z`):
  - `gross_tvl_usd`: $38606559469.00 [E-a28353cb1541]
  - `net_deduplicated_tvl_usd`: $15841206781.00 [E-a28353cb1541]
  - `excluded_double_or_borrowed_tvl_usd`: $22765352688.00 [E-a28353cb1541]
  - `excluded_tvl_pct`: 59.0% [E-a28353cb1541]
- [E-f9587ddb096c] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:49:34Z`):
  - `fees_24h_usd`: $1171595.00 [E-f9587ddb096c]
  - `fees_30d_usd`: $43678682.00 [E-f9587ddb096c]
  - `annualized_fees_usd`: $524144184.00 [E-f9587ddb096c]
- [E-b31f32b339e9] `exit_liquidity_audit.py` (`binance_depth:AAVEUSDT`, pinned `2026-12-02T23:49:34Z`):
  - `mid_price_usd`: $94.5200 [E-b31f32b339e9]
  - `cex_depth_plus_minus_2pct_usd`: $429700.11 [E-b31f32b339e9]
  - `elr_probe_size_usd`: $250000 [E-b31f32b339e9]
  - `sell_impact_50k_bps`: 10.2 bps [E-b31f32b339e9]
  - `sell_impact_250k_bps`: 40.0 bps [E-b31f32b339e9]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-b31f32b339e9]
  - `executable_liquidity_ratio_250k`: `0.9960` [E-b31f32b339e9]
- [E-33a6e796147c] `github_governance_audit.py` (`github_commits:aave-dao/aave-v3-origin`, pinned `2026-12-02T23:49:35Z`):
  - `commits_90d_total`: `1` [E-33a6e796147c]
  - `commits_90d_substantive`: `1` [E-33a6e796147c]
  - `unique_core_authors_90d`: `1` [E-33a6e796147c]
  - `commit_noise_pct`: 0.0% [E-33a6e796147c]
- [E-b074253d06dd] `github_governance_audit.py` (`snapshot_graphql:aave.eth`, pinned `2026-12-02T23:49:35Z`):
  - `recent_proposals_checked`: `0` [E-b074253d06dd]
  - `latest_proposal_votes`: `0` [E-b074253d06dd]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 (eip1967) delegates to impl=0x4295Fe69b3e978Eb511e4558B4407AD871612fCb admin=none (sourcify=match, etherscan_v2=verified, contract=PoolInstance) at block 26545829 [E-50be2ebe3738].
- **WARN (MEDIUM)** `economics_tvl`: 59.0% of gross TVL ($38606559469.00) sits in excluded borrowed/staking/double-counted buckets ($22765352688.00); net deduplicated TVL is $15841206781.00 [E-a28353cb1541].
