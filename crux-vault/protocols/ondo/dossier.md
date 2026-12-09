# Crux Forensic Dossier: Ondo Finance (`ondo`)

- **Canonical Asset:** `eip155:1` / `0xfAbA6f8e4a5E8Ab82F62fe7C39859FA577269BE3`
- **Category / Tier:** `rwa` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:48Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AONDOUSDT&tf=4h

## Verified Deterministic Receipts

- [E-ebd04041ce7a] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590353:0x3cac83026a52`):
  - `block_number`: `26590353` [E-ebd04041ce7a]
  - `is_upgradeable_proxy`: `false` [E-ebd04041ce7a]
  - `proxy_standard`: `none` [E-ebd04041ce7a]
  - `sourcify_verified`: `true` [E-ebd04041ce7a]
  - `etherscan_v2_verified`: `true` [E-ebd04041ce7a]
  - `source_verified_any`: `true` [E-ebd04041ce7a]
  - `live_decimals`: `18` [E-ebd04041ce7a]
  - `contract_name`: `Ondo` [E-ebd04041ce7a]
- [E-bcf529de9439] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:46Z`):
  - `gross_tvl_usd`: $0.00 [E-bcf529de9439]
  - `net_deduplicated_tvl_usd`: $0.00 [E-bcf529de9439]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-bcf529de9439]
  - `excluded_tvl_pct`: 0.0% [E-bcf529de9439]
- [E-015ba2966206] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:46Z`):
  - `fees_24h_usd`: $275743.00 [E-015ba2966206]
  - `fees_30d_usd`: $8346226.00 [E-015ba2966206]
  - `annualized_fees_usd`: $100154712.00 [E-015ba2966206]
- [E-94554ac87ca7] `exit_liquidity_audit.py` (`binance_depth:ONDOUSDT`, pinned `2026-12-09T04:49:47Z`):
  - `mid_price_usd`: $0.2250 [E-94554ac87ca7]
  - `cex_depth_plus_minus_2pct_usd`: $369884.26 [E-94554ac87ca7]
  - `elr_probe_size_usd`: $250000 [E-94554ac87ca7]
  - `sell_impact_50k_bps`: 15.8 bps [E-94554ac87ca7]
  - `sell_impact_250k_bps`: 86.8 bps [E-94554ac87ca7]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-94554ac87ca7]
  - `executable_liquidity_ratio_250k`: `0.9913` [E-94554ac87ca7]
- [E-2075b45ec6c4] `github_governance_audit.py` (`github_commits:ondoprotocol/ondo-protocol`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/ondoprotocol/ondo-protocol/commits

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
