# Crux Forensic Dossier: Orca (`orca`)

- **Canonical Asset:** `solana:mainnet-beta` / `orcaEKTdK7LKz57vaAYr9QeNsVEPfiu6QeMU1kektZE`
- **Category / Tier:** `dex` / `solana`
- **Generated (UTC):** 2026-12-09T04:50:01Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AORCAUSDT&tf=4h

## Verified Deterministic Receipts

- [E-adc97f4ee895] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267636`):
  - `solana_slot`: `479267636` [E-adc97f4ee895]
  - `is_token_2022`: `false` [E-adc97f4ee895]
  - `mint_authority_active`: `true` [E-adc97f4ee895]
  - `freeze_authority_active`: `false` [E-adc97f4ee895]
  - `extension_count`: `0` [E-adc97f4ee895]
  - `live_decimals`: `6` [E-adc97f4ee895]
- [E-51016ae4f77e] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:55Z`):
  - `gross_tvl_usd`: $200498999.00 [E-51016ae4f77e]
  - `net_deduplicated_tvl_usd`: $200498999.00 [E-51016ae4f77e]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-51016ae4f77e]
  - `excluded_tvl_pct`: 0.0% [E-51016ae4f77e]
- [E-9309ab0f036b] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:55Z`):
  - `fees_24h_usd`: $140632.00 [E-9309ab0f036b]
  - `fees_30d_usd`: $5266477.00 [E-9309ab0f036b]
  - `annualized_fees_usd`: $63197724.00 [E-9309ab0f036b]
- [E-4cda4d80c62a] `exit_liquidity_audit.py` (`binance_depth:ORCAUSDT`, pinned `2026-12-09T04:50:00Z`):
  - `mid_price_usd`: $1.0320 [E-4cda4d80c62a]
  - `cex_depth_plus_minus_2pct_usd`: $50177.79 [E-4cda4d80c62a]
  - `elr_probe_size_usd`: $250000 [E-4cda4d80c62a]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-4cda4d80c62a]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-4cda4d80c62a]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-4cda4d80c62a]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-4cda4d80c62a]
- [E-b585be03feb0] `github_governance_audit.py` (`github_commits:orca-so/whirlpools`, pinned `2026-12-09T04:50:00Z`):
  - `commits_90d_total`: `6` [E-b585be03feb0]
  - `commits_90d_substantive`: `6` [E-b585be03feb0]
  - `unique_core_authors_90d`: `2` [E-b585be03feb0]
  - `commit_noise_pct`: 0.0% [E-b585be03feb0]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (CRITICAL)** `solana_mint`: Active Solana control surfaces at slot 479267636: is_token_2022=False, mintAuthority=GwH3Hiv5mACLX3ufTw1pFsrhSPon5tdw252DBs4Rx4PV, freezeAuthority=revoked, extensions=[] [E-adc97f4ee895].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:ORCAUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$50177.79) [E-4cda4d80c62a].
