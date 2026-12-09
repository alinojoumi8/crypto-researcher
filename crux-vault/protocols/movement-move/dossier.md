# Crux Forensic Dossier: Movement (Post-Listing Governance Benchmark) (`movement-move`)

- **Canonical Asset:** `eip155:1` / `0x3073f7aAA4DB83f95e9FFf17424F71D4751a3073`
- **Category / Tier:** `l2_benchmark` / `distressed_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:07Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AMOVEUSDT&tf=4h

## Verified Deterministic Receipts

- [E-810b10fe0bb8] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590354:0xc15e938e431e`):
  - `block_number`: `26590354` [E-810b10fe0bb8]
  - `is_upgradeable_proxy`: `true` [E-810b10fe0bb8]
  - `proxy_standard`: `eip1967` [E-810b10fe0bb8]
  - `sourcify_verified`: `true` [E-810b10fe0bb8]
  - `etherscan_v2_verified`: `true` [E-810b10fe0bb8]
  - `source_verified_any`: `true` [E-810b10fe0bb8]
  - `live_decimals`: `8` [E-810b10fe0bb8]
  - `eip1967_implementation`: `0x2e2Bc0e2920578E0d46d1f83787b01f1d8094695` [E-810b10fe0bb8]
  - `eip1967_admin`: `0x8365AA031806A1ac2b31a5d3b8323020FC85DfEc` [E-810b10fe0bb8]
  - `contract_name`: `MOVETokenV2` [E-810b10fe0bb8]
- [E-a2088f0bed88] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:05Z`):
  - `gross_tvl_usd`: $0.00 [E-a2088f0bed88]
  - `net_deduplicated_tvl_usd`: $0.00 [E-a2088f0bed88]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-a2088f0bed88]
  - `excluded_tvl_pct`: 0.0% [E-a2088f0bed88]
- [E-66dadf88e09f] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:05Z`):
  - `fees_24h_usd`: $0.00 [E-66dadf88e09f]
  - `fees_30d_usd`: $1.70 [E-66dadf88e09f]
  - `annualized_fees_usd`: $20.40 [E-66dadf88e09f]
- [E-dfaaeb177c09] `exit_liquidity_audit.py` (`binance_depth:MOVEUSDT`, pinned `2026-12-09T04:50:06Z`):
  - `mid_price_usd`: $0.0037 [E-dfaaeb177c09]
  - `cex_depth_plus_minus_2pct_usd`: $19904.14 [E-dfaaeb177c09]
  - `elr_probe_size_usd`: $250000 [E-dfaaeb177c09]
  - `sell_impact_50k_bps`: `BOOK_EXHAUSTED` [E-dfaaeb177c09]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-dfaaeb177c09]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-dfaaeb177c09]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-dfaaeb177c09]
- [E-05dd0b72a9ff] `github_governance_audit.py` (`github_commits:movementlabsxyz/movement`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/movementlabsxyz/movement/commits

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x3073f7aAA4DB83f95e9FFf17424F71D4751a3073 (eip1967) delegates to impl=0x2e2Bc0e2920578E0d46d1f83787b01f1d8094695 admin=0x8365AA031806A1ac2b31a5d3b8323020FC85DfEc (sourcify=exact_match, etherscan_v2=verified, contract=MOVETokenV2) at block 26590354 [E-810b10fe0bb8].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:MOVEUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$19904.14) [E-dfaaeb177c09].
