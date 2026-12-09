# Crux Forensic Dossier: Wrapped Bitcoin (8-Decimal Custodial Benchmark) (`wbtc-ethereum`)

- **Canonical Asset:** `eip155:1` / `0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599`
- **Category / Tier:** `wrapped_btc` / `control_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:03Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3AWBTCUSDT&tf=4h

## Verified Deterministic Receipts

- [E-106e1a3763be] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590354:0xc15e938e431e`):
  - `block_number`: `26590354` [E-106e1a3763be]
  - `is_upgradeable_proxy`: `false` [E-106e1a3763be]
  - `proxy_standard`: `none` [E-106e1a3763be]
  - `sourcify_verified`: `true` [E-106e1a3763be]
  - `etherscan_v2_verified`: `true` [E-106e1a3763be]
  - `source_verified_any`: `true` [E-106e1a3763be]
  - `live_decimals`: `8` [E-106e1a3763be]
  - `contract_name`: `WBTC` [E-106e1a3763be]
- [E-9db36333f834] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:01Z`):
  - `gross_tvl_usd`: $5556691172.52 [E-9db36333f834]
  - `net_deduplicated_tvl_usd`: $5556691172.52 [E-9db36333f834]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-9db36333f834]
  - `excluded_tvl_pct`: 0.0% [E-9db36333f834]
- [E-6576a9be3a3a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:01Z`):
  - `fees_24h_usd`: $0.00 [E-6576a9be3a3a]
  - `fees_30d_usd`: $124594.94 [E-6576a9be3a3a]
  - `annualized_fees_usd`: $1495139.28 [E-6576a9be3a3a]
- [E-1c63d3de7af5] `exit_liquidity_audit.py` (`binance_depth:WBTCUSDT`, pinned `2026-12-09T04:50:02Z`):
  - `mid_price_usd`: $47565.5250 [E-1c63d3de7af5]
  - `cex_depth_plus_minus_2pct_usd`: $319490.41 [E-1c63d3de7af5]
  - `elr_probe_size_usd`: $250000 [E-1c63d3de7af5]
  - `sell_impact_50k_bps`: 1.9 bps [E-1c63d3de7af5]
  - `sell_impact_250k_bps`: 146.5 bps [E-1c63d3de7af5]
  - `sell_impact_1m_bps`: 1329.8 bps [E-1c63d3de7af5]
  - `executable_liquidity_ratio_250k`: `0.9854` [E-1c63d3de7af5]
- [E-8531ae40bb1c] `github_governance_audit.py` (`github_commits:WrappedBTC/bitcoin-token-smart-contracts`, pinned `2026-12-09T04:50:02Z`):
  - `commits_90d_total`: `0` [E-8531ae40bb1c]
  - `commits_90d_substantive`: `0` [E-8531ae40bb1c]
  - `unique_core_authors_90d`: `0` [E-8531ae40bb1c]
  - `commit_noise_pct`: 0.0% [E-8531ae40bb1c]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
