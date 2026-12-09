# Crux Forensic Dossier: Hyperliquid (`hyperliquid`)

- **Canonical Asset:** `hyperliquid:l1` / `native:HYPE`
- **Category / Tier:** `perp_dex` / `major_l1`
- **Generated (UTC):** 2026-12-02T23:50:48Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=hyperliquid-perp%3AHYPEUSDC&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Hyperliquid's Arbitrum bridge contract Bridge2 is non-upgradeable (proxy_standard none) and source-verified [E-0cb66ee349a4]. Deduplicated TVL is $7341785740.00 against gross $8095841572.00, excluding $754055832.00 (9.3%) [E-45ea6db264ac]. Annualized fees are $1254900600.00 [E-74749dcb37f1].

### Verified Discrepancies & Risk Structure
Exit liquidity is the HIGH-severity contradiction: mid price $64.3425 with ±2% depth of $249982.22 [E-fe5bdbed6b1e]. A $250000 probe returns BOOK_EXHAUSTED with executable_liquidity_ratio_250k 0.0000 [E-fe5bdbed6b1e], while a 50k sell costs 2.5 bps [E-fe5bdbed6b1e]. Governance velocity is thin: 1 commit in 90d, 1 substantive, 1 unique core author, 0.0% noise [E-419e2f9faac1].

### Key Monitoring Crux
Watch whether HYPE book depth rebuilds above the $250000 probe threshold [E-fe5bdbed6b1e], and whether single-author commit cadence [E-419e2f9faac1] persists alongside the 9.3% excluded TVL share [E-45ea6db264ac].

## Verified Deterministic Receipts

- [E-0cb66ee349a4] `evm_proxy_admin_audit.py` (`evm_jsonrpc:arbitrum-one-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `529597559:0x37a48aae2376`):
  - `block_number`: `529597559` [E-0cb66ee349a4]
  - `is_upgradeable_proxy`: `false` [E-0cb66ee349a4]
  - `proxy_standard`: `none` [E-0cb66ee349a4]
  - `sourcify_verified`: `true` [E-0cb66ee349a4]
  - `etherscan_v2_verified`: `true` [E-0cb66ee349a4]
  - `source_verified_any`: `true` [E-0cb66ee349a4]
  - `contract_name`: `Bridge2` [E-0cb66ee349a4]
- [E-45ea6db264ac] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:50:39Z`):
  - `gross_tvl_usd`: $8095841572.00 [E-45ea6db264ac]
  - `net_deduplicated_tvl_usd`: $7341785740.00 [E-45ea6db264ac]
  - `excluded_double_or_borrowed_tvl_usd`: $754055832.00 [E-45ea6db264ac]
  - `excluded_tvl_pct`: 9.3% [E-45ea6db264ac]
- [E-74749dcb37f1] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:50:39Z`):
  - `fees_24h_usd`: $3933726.00 [E-74749dcb37f1]
  - `fees_30d_usd`: $104575050.00 [E-74749dcb37f1]
  - `annualized_fees_usd`: $1254900600.00 [E-74749dcb37f1]
- [E-fe5bdbed6b1e] `exit_liquidity_audit.py` (`hyperliquid_l2Book:HYPE`, pinned `2026-12-02T23:50:41Z`):
  - `mid_price_usd`: $64.3425 [E-fe5bdbed6b1e]
  - `cex_depth_plus_minus_2pct_usd`: $249982.22 [E-fe5bdbed6b1e]
  - `elr_probe_size_usd`: $250000 [E-fe5bdbed6b1e]
  - `sell_impact_50k_bps`: 2.5 bps [E-fe5bdbed6b1e]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-fe5bdbed6b1e]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-fe5bdbed6b1e]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-fe5bdbed6b1e]
- [E-419e2f9faac1] `github_governance_audit.py` (`github_commits:hyperliquid-dex/hyperliquid-python-sdk`, pinned `2026-12-02T23:50:41Z`):
  - `commits_90d_total`: `1` [E-419e2f9faac1]
  - `commits_90d_substantive`: `1` [E-419e2f9faac1]
  - `unique_core_authors_90d`: `1` [E-419e2f9faac1]
  - `commit_noise_pct`: 0.0% [E-419e2f9faac1]

## Surfaced Discrepancies & Risk Flags

- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on hyperliquid_l2Book:HYPE: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$249982.22) [E-fe5bdbed6b1e].
