# Crux Forensic Dossier: Raydium (`raydium`)

- **Canonical Asset:** `solana:mainnet-beta` / `4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R`
- **Category / Tier:** `dex` / `solana`
- **Generated (UTC):** 2026-12-09T04:49:56Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ARAYUSDT&tf=4h

## Verified Deterministic Receipts

- [E-cdab47d4aa9a] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267617`):
  - `solana_slot`: `479267617` [E-cdab47d4aa9a]
  - `is_token_2022`: `false` [E-cdab47d4aa9a]
  - `mint_authority_active`: `false` [E-cdab47d4aa9a]
  - `freeze_authority_active`: `false` [E-cdab47d4aa9a]
  - `extension_count`: `0` [E-cdab47d4aa9a]
  - `live_decimals`: `6` [E-cdab47d4aa9a]
- [E-2c79504f3b06] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:51Z`):
  - `gross_tvl_usd`: $779550117.00 [E-2c79504f3b06]
  - `net_deduplicated_tvl_usd`: $671488403.00 [E-2c79504f3b06]
  - `excluded_double_or_borrowed_tvl_usd`: $108061714.00 [E-2c79504f3b06]
  - `excluded_tvl_pct`: 13.9% [E-2c79504f3b06]
- [E-264480d4d705] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:51Z`):
  - `fees_24h_usd`: $241611.00 [E-264480d4d705]
  - `fees_30d_usd`: $9593236.00 [E-264480d4d705]
  - `annualized_fees_usd`: $115118832.00 [E-264480d4d705]
- [E-d37b7531bd17] `exit_liquidity_audit.py` (`binance_depth:RAYUSDT`, pinned `2026-12-09T04:49:55Z`):
  - `mid_price_usd`: $1.1748 [E-d37b7531bd17]
  - `cex_depth_plus_minus_2pct_usd`: $217387.20 [E-d37b7531bd17]
  - `elr_probe_size_usd`: $250000 [E-d37b7531bd17]
  - `sell_impact_50k_bps`: 26.6 bps [E-d37b7531bd17]
  - `sell_impact_250k_bps`: 234.9 bps [E-d37b7531bd17]
  - `sell_impact_1m_bps`: 2022.0 bps [E-d37b7531bd17]
  - `executable_liquidity_ratio_250k`: `0.9765` [E-d37b7531bd17]
- [E-cea74c235880] `github_governance_audit.py` (`github_commits:raydium-io/raydium-clmm`, pinned `2026-12-09T04:49:55Z`):
  - `commits_90d_total`: `3` [E-cea74c235880]
  - `commits_90d_substantive`: `3` [E-cea74c235880]
  - `unique_core_authors_90d`: `2` [E-cea74c235880]
  - `commit_noise_pct`: 0.0% [E-cea74c235880]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
