# Crux Forensic Dossier: MakerDAO / Sky (MKR) (`maker-sky`)

- **Canonical Asset:** `eip155:1` / `0x9f8F72aA9304c8B593d555F12eF6589cC3A579A2`
- **Category / Tier:** `stablecoin_lending` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:36Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AMKRUSDT&tf=4h

## Verified Deterministic Receipts

- [E-4bea63db6fb3] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-4bea63db6fb3]
  - `is_upgradeable_proxy`: `false` [E-4bea63db6fb3]
  - `proxy_standard`: `none` [E-4bea63db6fb3]
  - `sourcify_verified`: `true` [E-4bea63db6fb3]
  - `etherscan_v2_verified`: `true` [E-4bea63db6fb3]
  - `source_verified_any`: `true` [E-4bea63db6fb3]
  - `live_decimals`: `18` [E-4bea63db6fb3]
  - `contract_name`: `DSToken` [E-4bea63db6fb3]
- [E-1a62ab309d4d] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:33Z`):
  - `gross_tvl_usd`: $4549833585.88 [E-1a62ab309d4d]
  - `net_deduplicated_tvl_usd`: $3849008043.03 [E-1a62ab309d4d]
  - `excluded_double_or_borrowed_tvl_usd`: $700825542.86 [E-1a62ab309d4d]
  - `excluded_tvl_pct`: 15.4% [E-1a62ab309d4d]
- [E-7ea98bd01b19] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:33Z`):
  - `fees_24h_usd`: $846669.00 [E-7ea98bd01b19]
  - `fees_30d_usd`: $26811218.00 [E-7ea98bd01b19]
  - `annualized_fees_usd`: $321734616.00 [E-7ea98bd01b19]
- [E-11588ec99131] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-34fd007d8a15] `github_governance_audit.py` (`github_commits:makerdao/dss`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/makerdao/dss/commits

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
