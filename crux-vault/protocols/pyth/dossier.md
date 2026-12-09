# Crux Forensic Dossier: Pyth Network (`pyth`)

- **Canonical Asset:** `solana:mainnet-beta` / `HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3`
- **Category / Tier:** `oracle_infra` / `solana`
- **Generated (UTC):** 2026-12-09T04:49:58Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3APYTHUSDT&tf=4h

## Verified Deterministic Receipts

- [E-3a8dc966c6c6] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267637`):
  - `solana_slot`: `479267637` [E-3a8dc966c6c6]
  - `is_token_2022`: `false` [E-3a8dc966c6c6]
  - `mint_authority_active`: `false` [E-3a8dc966c6c6]
  - `freeze_authority_active`: `false` [E-3a8dc966c6c6]
  - `extension_count`: `0` [E-3a8dc966c6c6]
  - `live_decimals`: `6` [E-3a8dc966c6c6]
- [E-88b329b59e6a] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:55Z`):
  - `gross_tvl_usd`: $89900886.90 [E-88b329b59e6a]
  - `net_deduplicated_tvl_usd`: $0.00 [E-88b329b59e6a]
  - `excluded_double_or_borrowed_tvl_usd`: $89900886.90 [E-88b329b59e6a]
  - `excluded_tvl_pct`: 100.0% [E-88b329b59e6a]
- [E-b1980abc83de] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-0a52bfc88f9f] `exit_liquidity_audit.py` (`binance_depth:PYTHUSDT`, pinned `2026-12-09T04:49:57Z`):
  - `mid_price_usd`: $0.0405 [E-0a52bfc88f9f]
  - `cex_depth_plus_minus_2pct_usd`: $94315.35 [E-0a52bfc88f9f]
  - `elr_probe_size_usd`: $250000 [E-0a52bfc88f9f]
  - `sell_impact_50k_bps`: 32.6 bps [E-0a52bfc88f9f]
  - `sell_impact_250k_bps`: 2522.7 bps [E-0a52bfc88f9f]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-0a52bfc88f9f]
  - `executable_liquidity_ratio_250k`: `0.7477` [E-0a52bfc88f9f]
- [E-9f3d0b5b375d] `github_governance_audit.py` (`github_commits:pyth-network/pyth-crosschain`, pinned `2026-12-09T04:49:57Z`):
  - `commits_90d_total`: `86` [E-9f3d0b5b375d]
  - `commits_90d_substantive`: `68` [E-9f3d0b5b375d]
  - `unique_core_authors_90d`: `6` [E-9f3d0b5b375d]
  - `commit_noise_pct`: 20.9% [E-9f3d0b5b375d]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 100.0% of gross TVL ($89900886.90) sits in excluded borrowed/staking/double-counted buckets ($89900886.90); net deduplicated TVL is $0.00 [E-88b329b59e6a].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:PYTHUSDT: $250K sell impact is 2522.7 bps (ELR=0.7477, +-2% depth=$94315.35) [E-0a52bfc88f9f].
