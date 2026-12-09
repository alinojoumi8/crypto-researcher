# Crux Forensic Dossier: Helium Network (`helium-hnt`)

- **Canonical Asset:** `solana:mainnet-beta` / `hntyVP6YFm1Hg25TN9WGLqM12b8TQmcknKrdu1oxWux`
- **Category / Tier:** `depin` / `solana`
- **Generated (UTC):** 2026-12-09T04:50:02Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AHNTUSDT&tf=4h

## Verified Deterministic Receipts

- [E-7b42dbe992bf] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267651`):
  - `solana_slot`: `479267651` [E-7b42dbe992bf]
  - `is_token_2022`: `false` [E-7b42dbe992bf]
  - `mint_authority_active`: `true` [E-7b42dbe992bf]
  - `freeze_authority_active`: `false` [E-7b42dbe992bf]
  - `extension_count`: `0` [E-7b42dbe992bf]
  - `live_decimals`: `8` [E-7b42dbe992bf]
- [E-4fdd66261fcd] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:59Z`):
  - `gross_tvl_usd`: $0.00 [E-4fdd66261fcd]
  - `net_deduplicated_tvl_usd`: $0.00 [E-4fdd66261fcd]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-4fdd66261fcd]
  - `excluded_tvl_pct`: 0.0% [E-4fdd66261fcd]
- [E-6633ce13775b] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:59Z`):
  - `fees_24h_usd`: $0.00 [E-6633ce13775b]
  - `fees_30d_usd`: $0.00 [E-6633ce13775b]
  - `annualized_fees_usd`: $0.00 [E-6633ce13775b]
- [E-93be0925c382] `exit_liquidity_audit.py` (`exit_liquidity_error`): [UNVERIFIED] — Exit liquidity probe failed: IndexError: list index out of range
- [E-71b8154bcf93] `github_governance_audit.py` (`github_commits:helium/helium-program-library`, pinned `2026-12-09T04:50:00Z`):
  - `commits_90d_total`: `100` [E-71b8154bcf93]
  - `commits_90d_substantive`: `69` [E-71b8154bcf93]
  - `unique_core_authors_90d`: `2` [E-71b8154bcf93]
  - `commit_noise_pct`: 31.0% [E-71b8154bcf93]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (CRITICAL)** `solana_mint`: Active Solana control surfaces at slot 479267651: is_token_2022=False, mintAuthority=3QqEkX1juz4bW8mCQBMJLWjEpHqYawvbEUvpc6iwYom3, freezeAuthority=revoked, extensions=[] [E-7b42dbe992bf].
