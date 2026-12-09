# Crux Forensic Dossier: Jito (`jito`)

- **Canonical Asset:** `solana:mainnet-beta` / `jtojtomepa8beP8AuQc6eXt5FriJwfFMwQx2v2f9mCL`
- **Category / Tier:** `liquid_staking` / `solana`
- **Generated (UTC):** 2026-12-02T23:51:57Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AJTOUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
JTO's mint_authority_active and freeze_authority_active are both false, extension_count 0, live_decimals 9, is_token_2022 false at slot 476759548 [E-029bb9db7df5]. Deduplicated economics show no double-counting: net_deduplicated_tvl_usd $715370914.54 equals gross_tvl_usd, excluded_tvl_pct 0.0 [E-a322e570d0fd]. The binding constraint is exit liquidity, not contract control.

### Verified Discrepancies & Risk Structure
- Exit liquidity CONTRADICTION (HIGH): elr_probe_size_usd $250000 returns sell_impact_250k_bps BOOK_EXHAUSTED with executable_liquidity_ratio_250k 0.0000, against cex_depth_plus_minus_2pct_usd $180324.93 [E-28a0b29361bf]. sell_impact_50k_bps is 47.9 [E-28a0b29361bf]. mid_price_usd $0.2298 [E-28a0b29361bf].
- Fee base: fees_24h_usd $215111.00, fees_30d_usd $6783921.00, annualized_fees_usd $81407052.00 [E-ebb056fe99a4].
- Code velocity: commits_90d_total 100, commits_90d_substantive 66, unique_core_authors_90d 19, commit_noise_pct 34.0 [E-6f4e34ecc8fc].

### Key Monitoring Crux
Whether cex_depth_plus_minus_2pct_usd $180324.93 [E-28a0b29361bf] expands enough to clear the $250000 probe without BOOK_EXHAUSTED, and whether commit_noise_pct 34.0 [E-6f4e34ecc8fc] compresses.

## Verified Deterministic Receipts

- [E-029bb9db7df5] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:476759548`):
  - `solana_slot`: `476759548` [E-029bb9db7df5]
  - `is_token_2022`: `false` [E-029bb9db7df5]
  - `mint_authority_active`: `false` [E-029bb9db7df5]
  - `freeze_authority_active`: `false` [E-029bb9db7df5]
  - `extension_count`: `0` [E-029bb9db7df5]
  - `live_decimals`: `9` [E-029bb9db7df5]
- [E-a322e570d0fd] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:51:41Z`):
  - `gross_tvl_usd`: $715370914.54 [E-a322e570d0fd]
  - `net_deduplicated_tvl_usd`: $715370914.54 [E-a322e570d0fd]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-a322e570d0fd]
  - `excluded_tvl_pct`: 0.0% [E-a322e570d0fd]
- [E-ebb056fe99a4] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:51:41Z`):
  - `fees_24h_usd`: $215111.00 [E-ebb056fe99a4]
  - `fees_30d_usd`: $6783921.00 [E-ebb056fe99a4]
  - `annualized_fees_usd`: $81407052.00 [E-ebb056fe99a4]
- [E-28a0b29361bf] `exit_liquidity_audit.py` (`binance_depth:JTOUSDT`, pinned `2026-12-02T23:51:46Z`):
  - `mid_price_usd`: $0.2298 [E-28a0b29361bf]
  - `cex_depth_plus_minus_2pct_usd`: $180324.93 [E-28a0b29361bf]
  - `elr_probe_size_usd`: $250000 [E-28a0b29361bf]
  - `sell_impact_50k_bps`: 47.9 bps [E-28a0b29361bf]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-28a0b29361bf]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-28a0b29361bf]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-28a0b29361bf]
- [E-6f4e34ecc8fc] `github_governance_audit.py` (`github_commits:jito-foundation/jito-solana`, pinned `2026-12-02T23:51:46Z`):
  - `commits_90d_total`: `100` [E-6f4e34ecc8fc]
  - `commits_90d_substantive`: `66` [E-6f4e34ecc8fc]
  - `unique_core_authors_90d`: `19` [E-6f4e34ecc8fc]
  - `commit_noise_pct`: 34.0% [E-6f4e34ecc8fc]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:JTOUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$180324.93) [E-28a0b29361bf].
