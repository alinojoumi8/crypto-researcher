# Crux Forensic Dossier: Marinade Finance (`marinade`)

- **Canonical Asset:** `solana:mainnet-beta` / `MNDEFzGvMt87ueuHvVU9VcTqsAP5b3fTGPsHuuPA5ey`
- **Category / Tier:** `liquid_staking` / `solana`
- **Generated (UTC):** 2026-12-09T04:49:58Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-spot%3ASOLUSDT&tf=4h

## Verified Deterministic Receipts

- [E-7dd7414f7c30] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:479267640`):
  - `solana_slot`: `479267640` [E-7dd7414f7c30]
  - `is_token_2022`: `false` [E-7dd7414f7c30]
  - `mint_authority_active`: `false` [E-7dd7414f7c30]
  - `freeze_authority_active`: `false` [E-7dd7414f7c30]
  - `extension_count`: `0` [E-7dd7414f7c30]
  - `live_decimals`: `9` [E-7dd7414f7c30]
- [E-5a7e91b82f67] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:56Z`):
  - `gross_tvl_usd`: $338565782.00 [E-5a7e91b82f67]
  - `net_deduplicated_tvl_usd`: $338565782.00 [E-5a7e91b82f67]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-5a7e91b82f67]
  - `excluded_tvl_pct`: 0.0% [E-5a7e91b82f67]
- [E-49e2db514a08] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:56Z`):
  - `fees_24h_usd`: $55739.00 [E-49e2db514a08]
  - `fees_30d_usd`: $2172547.00 [E-49e2db514a08]
  - `annualized_fees_usd`: $26070564.00 [E-49e2db514a08]
- [E-2f21dce28780] `exit_liquidity_audit.py` (`binance_depth:MNDEUSDT`): [UNVERIFIED] — Binance depth returned HTTP 400 for MNDEUSDT
- [E-379d9fa786c7] `github_governance_audit.py` (`github_commits:marinade-finance/liquid-staking-program`, pinned `2026-12-09T04:49:58Z`):
  - `commits_90d_total`: `6` [E-379d9fa786c7]
  - `commits_90d_substantive`: `6` [E-379d9fa786c7]
  - `unique_core_authors_90d`: `3` [E-379d9fa786c7]
  - `commit_noise_pct`: 0.0% [E-379d9fa786c7]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
