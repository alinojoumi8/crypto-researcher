# Crux Forensic Dossier: Wormhole (`wormhole`)

- **Canonical Asset:** `solana:mainnet-beta` / `85VBFQZC9TZkfaptBWjvUw7YbZjy52A6mjtPGjstQAmQ`
- **Category / Tier:** `bridge_infra` / `solana`
- **Generated (UTC):** 2026-12-09T04:50:03Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AWUSDT&tf=4h

## Verified Deterministic Receipts

- [E-ba5c2fee6634] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267644`):
  - `solana_slot`: `479267644` [E-ba5c2fee6634]
  - `is_token_2022`: `false` [E-ba5c2fee6634]
  - `mint_authority_active`: `false` [E-ba5c2fee6634]
  - `freeze_authority_active`: `false` [E-ba5c2fee6634]
  - `extension_count`: `0` [E-ba5c2fee6634]
  - `live_decimals`: `6` [E-ba5c2fee6634]
- [E-572214a7e202] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:57Z`):
  - `gross_tvl_usd`: $860814616.07 [E-572214a7e202]
  - `net_deduplicated_tvl_usd`: $860814616.07 [E-572214a7e202]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-572214a7e202]
  - `excluded_tvl_pct`: 0.0% [E-572214a7e202]
- [E-7106e0aa947c] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:57Z`):
  - `fees_24h_usd`: $169.00 [E-7106e0aa947c]
  - `fees_30d_usd`: $13075.00 [E-7106e0aa947c]
  - `annualized_fees_usd`: $156900.00 [E-7106e0aa947c]
- [E-41d3c90d11af] `exit_liquidity_audit.py` (`binance_depth:WUSDT`, pinned `2026-12-09T04:50:02Z`):
  - `mid_price_usd`: $0.0071 [E-41d3c90d11af]
  - `cex_depth_plus_minus_2pct_usd`: $102937.43 [E-41d3c90d11af]
  - `elr_probe_size_usd`: $250000 [E-41d3c90d11af]
  - `sell_impact_50k_bps`: 81.4 bps [E-41d3c90d11af]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-41d3c90d11af]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-41d3c90d11af]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-41d3c90d11af]
- [E-64fe6cdfc973] `github_governance_audit.py` (`github_commits:wormhole-foundation/wormhole`, pinned `2026-12-09T04:50:02Z`):
  - `commits_90d_total`: `54` [E-64fe6cdfc973]
  - `commits_90d_substantive`: `50` [E-64fe6cdfc973]
  - `unique_core_authors_90d`: `12` [E-64fe6cdfc973]
  - `commit_noise_pct`: 7.4% [E-64fe6cdfc973]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:WUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$102937.43) [E-41d3c90d11af].
