# Crux Forensic Dossier: Maple Finance (SYRUP) (`maple`)

- **Canonical Asset:** `eip155:1` / `0x643C4E15d7d62Ad0aBeC4a9BD4b001aA3Ef52d66`
- **Category / Tier:** `rwa_lending` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:50Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ASYRUPUSDT&tf=4h

## Verified Deterministic Receipts

- [E-2f494784e204] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-2f494784e204]
  - `is_upgradeable_proxy`: `true` [E-2f494784e204]
  - `proxy_standard`: `eip1967` [E-2f494784e204]
  - `sourcify_verified`: `true` [E-2f494784e204]
  - `etherscan_v2_verified`: `true` [E-2f494784e204]
  - `source_verified_any`: `true` [E-2f494784e204]
  - `live_decimals`: `18` [E-2f494784e204]
  - `eip1967_implementation`: `0x6eD767EBCfF51533E5181f7bf818F2b9bD767aec` [E-2f494784e204]
  - `contract_name`: `MapleToken` [E-2f494784e204]
- [E-39a3074904f6] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:47Z`):
  - `gross_tvl_usd`: $3609281197.03 [E-39a3074904f6]
  - `net_deduplicated_tvl_usd`: $1806677800.07 [E-39a3074904f6]
  - `excluded_double_or_borrowed_tvl_usd`: $1802603396.96 [E-39a3074904f6]
  - `excluded_tvl_pct`: 49.9% [E-39a3074904f6]
- [E-2129ac77b4db] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:47Z`):
  - `fees_24h_usd`: $5886.00 [E-2129ac77b4db]
  - `fees_30d_usd`: $9731670.00 [E-2129ac77b4db]
  - `annualized_fees_usd`: $116780040.00 [E-2129ac77b4db]
- [E-291268336579] `exit_liquidity_audit.py` (`binance_depth:SYRUPUSDT`, pinned `2026-12-09T04:49:49Z`):
  - `mid_price_usd`: $0.0786 [E-291268336579]
  - `cex_depth_plus_minus_2pct_usd`: $146484.93 [E-291268336579]
  - `elr_probe_size_usd`: $250000 [E-291268336579]
  - `sell_impact_50k_bps`: 76.3 bps [E-291268336579]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-291268336579]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-291268336579]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-291268336579]
- [E-b25148c42362] `github_governance_audit.py` (`github_commits:maple-labs/maple-core-v2`, pinned `2026-12-09T04:49:49Z`):
  - `commits_90d_total`: `37` [E-b25148c42362]
  - `commits_90d_substantive`: `36` [E-b25148c42362]
  - `unique_core_authors_90d`: `4` [E-b25148c42362]
  - `commit_noise_pct`: 2.7% [E-b25148c42362]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x643C4E15d7d62Ad0aBeC4a9BD4b001aA3Ef52d66 (eip1967) delegates to impl=0x6eD767EBCfF51533E5181f7bf818F2b9bD767aec admin=none (sourcify=exact_match, etherscan_v2=verified, contract=MapleToken) at block 26590353 [E-2f494784e204].
- **WARN (MEDIUM)** `economics_tvl`: 49.9% of gross TVL ($3609281197.03) sits in excluded borrowed/staking/double-counted buckets ($1802603396.96); net deduplicated TVL is $1806677800.07 [E-39a3074904f6].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:SYRUPUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$146484.93) [E-291268336579].
