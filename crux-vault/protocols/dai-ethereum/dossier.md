# Crux Forensic Dossier: Dai Stablecoin (`dai-ethereum`)

- **Canonical Asset:** `eip155:1` / `0x6B175474E89094C44Da98b954EedeAC495271d0F`
- **Category / Tier:** `stablecoin_defi` / `control_benchmark`
- **Generated (UTC):** 2026-12-09T04:50:04Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3ADAIUSDT&tf=4h

## Verified Deterministic Receipts

- [E-170b833663d2] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590354:0xc15e938e431e`):
  - `block_number`: `26590354` [E-170b833663d2]
  - `is_upgradeable_proxy`: `false` [E-170b833663d2]
  - `proxy_standard`: `none` [E-170b833663d2]
  - `sourcify_verified`: `true` [E-170b833663d2]
  - `etherscan_v2_verified`: `true` [E-170b833663d2]
  - `source_verified_any`: `true` [E-170b833663d2]
  - `live_decimals`: `18` [E-170b833663d2]
  - `contract_name`: `Dai` [E-170b833663d2]
- [E-7cd2e3993129] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:50:03Z`):
  - `gross_tvl_usd`: $4549833585.88 [E-7cd2e3993129]
  - `net_deduplicated_tvl_usd`: $3849008043.03 [E-7cd2e3993129]
  - `excluded_double_or_borrowed_tvl_usd`: $700825542.86 [E-7cd2e3993129]
  - `excluded_tvl_pct`: 15.4% [E-7cd2e3993129]
- [E-a0554f2040f8] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:50:03Z`):
  - `fees_24h_usd`: $846669.00 [E-a0554f2040f8]
  - `fees_30d_usd`: $26811218.00 [E-a0554f2040f8]
  - `annualized_fees_usd`: $321734616.00 [E-a0554f2040f8]
- [E-7cb64346c943] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-05bb35e23448] `github_governance_audit.py` (`github_commits:makerdao/dss`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/makerdao/dss/commits

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
