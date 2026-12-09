# Crux Forensic Dossier: Coinbase Wrapped Staked ETH (Centralized LST Proxy) (`cbeth-coinbase`)

- **Canonical Asset:** `eip155:1` / `0xBe9895146f7AF43049ca1c1AE358B0541Ea49704`
- **Category / Tier:** `liquid_staking` / `control_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:06Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3AETHUSDT&tf=4h

## Verified Deterministic Receipts

- [E-3ab38b7604e2] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590354:0xc15e938e431e`):
  - `block_number`: `26590354` [E-3ab38b7604e2]
  - `is_upgradeable_proxy`: `true` [E-3ab38b7604e2]
  - `proxy_standard`: `zeppelinos_legacy` [E-3ab38b7604e2]
  - `sourcify_verified`: `true` [E-3ab38b7604e2]
  - `etherscan_v2_verified`: `true` [E-3ab38b7604e2]
  - `source_verified_any`: `true` [E-3ab38b7604e2]
  - `live_decimals`: `18` [E-3ab38b7604e2]
  - `eip1967_implementation`: `0x31724cA0C982A31fbb5C57f4217AB585271fc9a5` [E-3ab38b7604e2]
  - `contract_name`: `StakedTokenV1` [E-3ab38b7604e2]
- [E-21cb14cdeda0] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:04Z`):
  - `gross_tvl_usd`: $277043781.56 [E-21cb14cdeda0]
  - `net_deduplicated_tvl_usd`: $277043781.56 [E-21cb14cdeda0]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-21cb14cdeda0]
  - `excluded_tvl_pct`: 0.0% [E-21cb14cdeda0]
- [E-bd8c52486ee0] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:04Z`):
  - `fees_24h_usd`: $45101.00 [E-bd8c52486ee0]
  - `fees_30d_usd`: $1828587.00 [E-bd8c52486ee0]
  - `annualized_fees_usd`: $21943044.00 [E-bd8c52486ee0]
- [E-4e8d54f178cb] `exit_liquidity_audit.py` (`binance_depth:ETHUSDT`, pinned `2026-12-09T04:50:06Z`):
  - `mid_price_usd`: $1423.8050 [E-4e8d54f178cb]
  - `cex_depth_plus_minus_2pct_usd`: $14357961.51 [E-4e8d54f178cb]
  - `elr_probe_size_usd`: $250000 [E-4e8d54f178cb]
  - `sell_impact_50k_bps`: 0.1 bps [E-4e8d54f178cb]
  - `sell_impact_250k_bps`: 1.1 bps [E-4e8d54f178cb]
  - `sell_impact_1m_bps`: 3.4 bps [E-4e8d54f178cb]
  - `executable_liquidity_ratio_250k`: `0.9999` [E-4e8d54f178cb]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0xBe9895146f7AF43049ca1c1AE358B0541Ea49704 (zeppelinos_legacy) delegates to impl=0x31724cA0C982A31fbb5C57f4217AB585271fc9a5 admin=none (sourcify=exact_match, etherscan_v2=verified, contract=StakedTokenV1) at block 26590354 [E-3ab38b7604e2].
