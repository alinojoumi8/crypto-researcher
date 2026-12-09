# Crux Forensic Dossier: Blur (Unlock & Incentive Decay Benchmark) (`blur`)

- **Canonical Asset:** `eip155:1` / `0x5283D291DBCF85356A21bA090E6db59121208b44`
- **Category / Tier:** `nft_dex` / `distressed_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:07Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ABLURUSDT&tf=4h

## Verified Deterministic Receipts

- [E-73e76e998e10] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590355:0x4a6ba74e349d`):
  - `block_number`: `26590355` [E-73e76e998e10]
  - `is_upgradeable_proxy`: `false` [E-73e76e998e10]
  - `proxy_standard`: `none` [E-73e76e998e10]
  - `sourcify_verified`: `true` [E-73e76e998e10]
  - `etherscan_v2_verified`: `true` [E-73e76e998e10]
  - `source_verified_any`: `true` [E-73e76e998e10]
  - `live_decimals`: `18` [E-73e76e998e10]
  - `contract_name`: `BlurToken` [E-73e76e998e10]
- [E-0b142ff011e9] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:05Z`):
  - `gross_tvl_usd`: $7107833.00 [E-0b142ff011e9]
  - `net_deduplicated_tvl_usd`: $6976213.00 [E-0b142ff011e9]
  - `excluded_double_or_borrowed_tvl_usd`: $131620.00 [E-0b142ff011e9]
  - `excluded_tvl_pct`: 1.9% [E-0b142ff011e9]
- [E-84c1c956278a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:05Z`):
  - `fees_24h_usd`: $0.00 [E-84c1c956278a]
  - `fees_30d_usd`: $6.19 [E-84c1c956278a]
  - `annualized_fees_usd`: $74.28 [E-84c1c956278a]
- [E-113f2a3faed5] `exit_liquidity_audit.py` (`binance_depth:BLURUSDT`, pinned `2026-12-09T04:50:07Z`):
  - `mid_price_usd`: $0.0033 [E-113f2a3faed5]
  - `cex_depth_plus_minus_2pct_usd`: $36978.26 [E-113f2a3faed5]
  - `elr_probe_size_usd`: $250000 [E-113f2a3faed5]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-113f2a3faed5]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-113f2a3faed5]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-113f2a3faed5]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-113f2a3faed5]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:BLURUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$36978.26) [E-113f2a3faed5].
