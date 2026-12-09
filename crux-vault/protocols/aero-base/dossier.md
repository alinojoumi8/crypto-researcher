# Crux Forensic Dossier: Aerodrome Finance (`aero-base`)

- **Canonical Asset:** `eip155:8453` / `0x940181a94A35A4569E4529A3CDfB74e38FD98631`
- **Category / Tier:** `dex` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:55Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AAEROUSDT&tf=4h

## Verified Deterministic Receipts

- [E-1b9d2a432085] `evm_proxy_admin_audit.py` (`evm_jsonrpc:base-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `68007149:0x93503c2155a2`):
  - `block_number`: `68007149` [E-1b9d2a432085]
  - `is_upgradeable_proxy`: `false` [E-1b9d2a432085]
  - `proxy_standard`: `none` [E-1b9d2a432085]
  - `sourcify_verified`: `true` [E-1b9d2a432085]
  - `etherscan_v2_verified`: `true` [E-1b9d2a432085]
  - `source_verified_any`: `true` [E-1b9d2a432085]
  - `live_decimals`: `18` [E-1b9d2a432085]
  - `contract_name`: `Aero` [E-1b9d2a432085]
- [E-c0caf8f08222] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:45Z`):
  - `gross_tvl_usd`: $234237610.00 [E-c0caf8f08222]
  - `net_deduplicated_tvl_usd`: $234237610.00 [E-c0caf8f08222]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-c0caf8f08222]
  - `excluded_tvl_pct`: 0.0% [E-c0caf8f08222]
- [E-d88080a14c85] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:45Z`):
  - `fees_24h_usd`: $276492.48 [E-d88080a14c85]
  - `fees_30d_usd`: $11321133.29 [E-d88080a14c85]
  - `annualized_fees_usd`: $135853599.48 [E-d88080a14c85]
- [E-ab6fb61e66bc] `exit_liquidity_audit.py` (`binance_depth:AEROUSDT`, pinned `2026-12-09T04:49:55Z`):
  - `mid_price_usd`: $0.3079 [E-ab6fb61e66bc]
  - `cex_depth_plus_minus_2pct_usd`: $108883.38 [E-ab6fb61e66bc]
  - `elr_probe_size_usd`: $250000 [E-ab6fb61e66bc]
  - `sell_impact_50k_bps`: 34.1 bps [E-ab6fb61e66bc]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-ab6fb61e66bc]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-ab6fb61e66bc]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-ab6fb61e66bc]
- [E-900ae05ec9ba] `github_governance_audit.py` (`github_commits:aerodrome-finance/contracts`, pinned `2026-12-09T04:49:55Z`):
  - `commits_90d_total`: `0` [E-900ae05ec9ba]
  - `commits_90d_substantive`: `0` [E-900ae05ec9ba]
  - `unique_core_authors_90d`: `0` [E-900ae05ec9ba]
  - `commit_noise_pct`: 0.0% [E-900ae05ec9ba]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:AEROUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$108883.38) [E-ab6fb61e66bc].
