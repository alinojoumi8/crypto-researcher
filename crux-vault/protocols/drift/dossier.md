# Crux Forensic Dossier: Drift Protocol (`drift`)

- **Canonical Asset:** `solana:mainnet-beta` / `DriFtupJYLTosbwoN8koMbEYSx54aFAVLddWsbksjwg7`
- **Category / Tier:** `perp_dex` / `solana`
- **Generated (UTC):** 2026-12-09T04:49:56Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ADRIFTUSDT&tf=4h

## Verified Deterministic Receipts

- [E-08ba1adbe365] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267628`):
  - `solana_slot`: `479267628` [E-08ba1adbe365]
  - `is_token_2022`: `false` [E-08ba1adbe365]
  - `mint_authority_active`: `false` [E-08ba1adbe365]
  - `freeze_authority_active`: `false` [E-08ba1adbe365]
  - `extension_count`: `0` [E-08ba1adbe365]
  - `live_decimals`: `6` [E-08ba1adbe365]
- [E-38acf32d61ed] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:53Z`):
  - `gross_tvl_usd`: $126607585.00 [E-38acf32d61ed]
  - `net_deduplicated_tvl_usd`: $126607585.00 [E-38acf32d61ed]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-38acf32d61ed]
  - `excluded_tvl_pct`: 0.0% [E-38acf32d61ed]
- [E-1c6cb30cea2e] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:53Z`):
  - `fees_24h_usd`: $20857.00 [E-1c6cb30cea2e]
  - `fees_30d_usd`: $763197.00 [E-1c6cb30cea2e]
  - `annualized_fees_usd`: $9158364.00 [E-1c6cb30cea2e]
- [E-f69579626a85] `exit_liquidity_audit.py` (`binance_depth:DRIFTUSDT`): [UNVERIFIED] — Binance depth returned HTTP 400 for DRIFTUSDT
- [E-c3b65a278b40] `github_governance_audit.py` (`github_commits:drift-labs/protocol-v2`): [UNVERIFIED] — GitHub fetch error: ProxySecurityError: Blocked HTTP redirect (301) from https://api.github.com/repos/drift-labs/protocol-v2/commits

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
