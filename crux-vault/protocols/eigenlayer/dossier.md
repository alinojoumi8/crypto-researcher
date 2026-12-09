# Crux Forensic Dossier: EigenLayer (`eigenlayer`)

- **Canonical Asset:** `eip155:1` / `0xec53bF9167f50cDEB3Ae105f56099aaaB9061F83`
- **Category / Tier:** `restaking` / `high_complexity`
- **Generated (UTC):** 2026-12-02T23:52:59Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AEIGENUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
- [UNVERIFIED] Automated LLM synthesis was blocked by Universal Gate D2 after 2 attempts (0 citation/numeric violations). Rely strictly on the verified receipts above ([E-3a75ceae3499], [E-965492c761d3], [E-1db2da298e03]).

## Verified Deterministic Receipts

- [E-3a75ceae3499] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545845:0x41e048790f5a`):
  - `block_number`: `26545845` [E-3a75ceae3499]
  - `is_upgradeable_proxy`: `true` [E-3a75ceae3499]
  - `proxy_standard`: `eip1967` [E-3a75ceae3499]
  - `sourcify_verified`: `true` [E-3a75ceae3499]
  - `etherscan_v2_verified`: `true` [E-3a75ceae3499]
  - `source_verified_any`: `true` [E-3a75ceae3499]
  - `live_decimals`: `18` [E-3a75ceae3499]
  - `eip1967_implementation`: `0xa7536C85898dC424c6BFe8592F983661f830656A` [E-3a75ceae3499]
  - `eip1967_admin`: `0x8b9566AdA63B64d1E1dcF1418b43fd1433b72444` [E-3a75ceae3499]
  - `contract_name`: `StrategyManager` [E-3a75ceae3499]
- [E-965492c761d3] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:52:46Z`):
  - `gross_tvl_usd`: $4195237507.13 [E-965492c761d3]
  - `net_deduplicated_tvl_usd`: $4135559136.19 [E-965492c761d3]
  - `excluded_double_or_borrowed_tvl_usd`: $59678370.94 [E-965492c761d3]
  - `excluded_tvl_pct`: 1.4% [E-965492c761d3]
- [E-1db2da298e03] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:52:46Z`):
  - `fees_24h_usd`: $309.00 [E-1db2da298e03]
  - `fees_30d_usd`: $171085.97 [E-1db2da298e03]
  - `annualized_fees_usd`: $2053031.64 [E-1db2da298e03]
- [E-3f784facd920] `exit_liquidity_audit.py` (`binance_depth:EIGENUSDT`, pinned `2026-12-02T23:52:47Z`):
  - `mid_price_usd`: $0.1040 [E-3f784facd920]
  - `cex_depth_plus_minus_2pct_usd`: $150619.50 [E-3f784facd920]
  - `elr_probe_size_usd`: $250000 [E-3f784facd920]
  - `sell_impact_50k_bps`: 29.4 bps [E-3f784facd920]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-3f784facd920]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-3f784facd920]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-3f784facd920]
- [E-b629d069de60] `github_governance_audit.py` (`github_commits:Layr-Labs/eigenlayer-contracts`, pinned `2026-12-02T23:52:48Z`):
  - `commits_90d_total`: `1` [E-b629d069de60]
  - `commits_90d_substantive`: `1` [E-b629d069de60]
  - `unique_core_authors_90d`: `1` [E-b629d069de60]
  - `commit_noise_pct`: 0.0% [E-b629d069de60]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x858646372CC42E1A627fcE94aa7A7033e7CF075A (eip1967) delegates to impl=0xa7536C85898dC424c6BFe8592F983661f830656A admin=0x8b9566AdA63B64d1E1dcF1418b43fd1433b72444 (sourcify=exact_match, etherscan_v2=verified, contract=StrategyManager) at block 26545845 [E-3a75ceae3499].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:EIGENUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$150619.50) [E-3f784facd920].
