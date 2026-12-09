# Crux Forensic Dossier: MANTRA (Distressed Liquidity Benchmark) (`mantra-om`)

- **Canonical Asset:** `eip155:1` / `0x3593D125a4f7849a1B059E64F4517A86Dd60c95d`
- **Category / Tier:** `rwa_benchmark` / `distressed_benchmark`
- **Generated (UTC):** 2026-12-02T23:53:18Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AOMUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
mantra-om (0x3593D125a4f7849a1B059E64F4517A86Dd60c95d) is a non-upgradeable, source-verified ERC-20 (OMTokenV2, 18 decimals) observed at block 26545848 [E-685fe640abc8]. The control plane is immutable: is_upgradeable_proxy false, proxy_standard none [E-685fe640abc8]. Deduplicated economics and executable exit depth remain unproven because both telemetry paths failed.

### Verified Discrepancies & Risk Structure
- Control plane: no proxy admin surface; Sourcify and Etherscan v2 both verified [E-685fe640abc8].
- Economics: DefiLlama /protocol and /summary/fees both returned HTTP 400 [UNVERIFIED] [E-3256c6d0042e] [E-94023e3fd9e3].
- Exit liquidity: probe failed with IndexError, yielding no depth metrics [UNVERIFIED] [E-83f070c26229].
- Code velocity: 9 commits over 90d, 9 substantive, 3 unique core authors, commit_noise_pct 0.0% [E-4a293f09c79d].

### Key Monitoring Crux
The binding unknown is executable exit liquidity: with economics and depth feeds failing, only contract-level immutability and 0.0% commit noise [E-4a293f09c79d] are receipt-backed. Re-probing exit liquidity and the DefiLlama endpoints is the crux that would convert [UNVERIFIED] gaps into verified structure.

## Verified Deterministic Receipts

- [E-685fe640abc8] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545848:0x645768d581dd`):
  - `block_number`: `26545848` [E-685fe640abc8]
  - `is_upgradeable_proxy`: `false` [E-685fe640abc8]
  - `proxy_standard`: `none` [E-685fe640abc8]
  - `sourcify_verified`: `true` [E-685fe640abc8]
  - `etherscan_v2_verified`: `true` [E-685fe640abc8]
  - `source_verified_any`: `true` [E-685fe640abc8]
  - `live_decimals`: `18` [E-685fe640abc8]
  - `contract_name`: `OMTokenV2` [E-685fe640abc8]
- [E-3256c6d0042e] `protocol_economics_audit.py` (`defillama_free:protocol`): [UNVERIFIED] — DefiLlama /protocol returned HTTP 400
- [E-94023e3fd9e3] `protocol_economics_audit.py` (`defillama_free:summary_fees`): [UNVERIFIED] — DefiLlama /summary/fees returned HTTP 400
- [E-83f070c26229] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-4a293f09c79d] `github_governance_audit.py` (`github_commits:MANTRA-Chain/mantrachain`, pinned `2026-12-02T23:53:13Z`):
  - `commits_90d_total`: `9` [E-4a293f09c79d]
  - `commits_90d_substantive`: `9` [E-4a293f09c79d]
  - `unique_core_authors_90d`: `3` [E-4a293f09c79d]
  - `commit_noise_pct`: 0.0% [E-4a293f09c79d]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
