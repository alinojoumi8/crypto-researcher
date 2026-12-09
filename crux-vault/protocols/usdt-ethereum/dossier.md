# Crux Forensic Dossier: Tether USD (Non-Standard 6-Decimal Benchmark) (`usdt-ethereum`)

- **Canonical Asset:** `eip155:1` / `0xdAC17F958D2ee523a2206206994597C13D831ec7`
- **Category / Tier:** `stablecoin_control` / `control_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:02Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3AUSDCUSDT&tf=4h

## Verified Deterministic Receipts

- [E-083ed346167d] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590354:0xc15e938e431e`):
  - `block_number`: `26590354` [E-083ed346167d]
  - `is_upgradeable_proxy`: `false` [E-083ed346167d]
  - `proxy_standard`: `none` [E-083ed346167d]
  - `sourcify_verified`: `true` [E-083ed346167d]
  - `etherscan_v2_verified`: `true` [E-083ed346167d]
  - `source_verified_any`: `true` [E-083ed346167d]
  - `live_decimals`: `6` [E-083ed346167d]
  - `contract_name`: `TetherToken` [E-083ed346167d]
- [E-6cb148528343] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:01Z`):
  - `gross_tvl_usd`: $0.00 [E-6cb148528343]
  - `net_deduplicated_tvl_usd`: $0.00 [E-6cb148528343]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-6cb148528343]
  - `excluded_tvl_pct`: 0.0% [E-6cb148528343]
- [E-ef77eb6ae117] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:01Z`):
  - `fees_24h_usd`: $16800841.00 [E-ef77eb6ae117]
  - `fees_30d_usd`: $509151543.00 [E-ef77eb6ae117]
  - `annualized_fees_usd`: $6109818516.00 [E-ef77eb6ae117]
- [E-0d0f6f76403d] `exit_liquidity_audit.py` (`binance_depth:USDCUSDT`, pinned `2026-12-09T04:50:02Z`):
  - `mid_price_usd`: $1.0007 [E-0d0f6f76403d]
  - `cex_depth_plus_minus_2pct_usd`: $66969444.85 [E-0d0f6f76403d]
  - `elr_probe_size_usd`: $250000 [E-0d0f6f76403d]
  - `sell_impact_50k_bps`: 0.0 bps [E-0d0f6f76403d]
  - `sell_impact_250k_bps`: 0.0 bps [E-0d0f6f76403d]
  - `sell_impact_1m_bps`: 0.0 bps [E-0d0f6f76403d]
  - `executable_liquidity_ratio_250k`: `1.0000` [E-0d0f6f76403d]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
