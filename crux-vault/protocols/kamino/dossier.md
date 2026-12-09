# Crux Forensic Dossier: Kamino Finance (`kamino`)

- **Canonical Asset:** `solana:mainnet-beta` / `KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS`
- **Category / Tier:** `lending` / `solana`
- **Generated (UTC):** 2026-12-02T23:52:15Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AKMNOUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
- [UNVERIFIED] Automated LLM synthesis was blocked by Universal Gate D2 after 2 attempts (0 citation/numeric violations). Rely strictly on the verified receipts above ([E-6419af27ec45], [E-e7611a285f0f], [E-85886b31622e]).

## Verified Deterministic Receipts

- [E-6419af27ec45] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:476759627`):
  - `solana_slot`: `476759627` [E-6419af27ec45]
  - `is_token_2022`: `false` [E-6419af27ec45]
  - `mint_authority_active`: `false` [E-6419af27ec45]
  - `freeze_authority_active`: `false` [E-6419af27ec45]
  - `extension_count`: `0` [E-6419af27ec45]
  - `live_decimals`: `6` [E-6419af27ec45]
- [E-e7611a285f0f] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:51:57Z`):
  - `gross_tvl_usd`: $2737502507.00 [E-e7611a285f0f]
  - `net_deduplicated_tvl_usd`: $1176851713.00 [E-e7611a285f0f]
  - `excluded_double_or_borrowed_tvl_usd`: $1560650794.00 [E-e7611a285f0f]
  - `excluded_tvl_pct`: 57.0% [E-e7611a285f0f]
- [E-85886b31622e] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:51:57Z`):
  - `fees_24h_usd`: $127548.00 [E-85886b31622e]
  - `fees_30d_usd`: $4004409.00 [E-85886b31622e]
  - `annualized_fees_usd`: $48052908.00 [E-85886b31622e]
- [E-edb8a4171fd0] `exit_liquidity_audit.py` (`binance_depth:KMNOUSDT`, pinned `2026-12-02T23:52:02Z`):
  - `mid_price_usd`: $0.0222 [E-edb8a4171fd0]
  - `cex_depth_plus_minus_2pct_usd`: $349761.33 [E-edb8a4171fd0]
  - `elr_probe_size_usd`: $250000 [E-edb8a4171fd0]
  - `sell_impact_50k_bps`: 67.3 bps [E-edb8a4171fd0]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-edb8a4171fd0]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-edb8a4171fd0]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-edb8a4171fd0]
- [E-94b320bf6418] `github_governance_audit.py` (`github_commits:Kamino-Finance/klend`, pinned `2026-12-02T23:52:02Z`):
  - `commits_90d_total`: `8` [E-94b320bf6418]
  - `commits_90d_substantive`: `8` [E-94b320bf6418]
  - `unique_core_authors_90d`: `1` [E-94b320bf6418]
  - `commit_noise_pct`: 0.0% [E-94b320bf6418]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 57.0% of gross TVL ($2737502507.00) sits in excluded borrowed/staking/double-counted buckets ($1560650794.00); net deduplicated TVL is $1176851713.00 [E-e7611a285f0f].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:KMNOUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$349761.33) [E-edb8a4171fd0].
