# Crux Forensic Dossier: Pendle (`pendle`)

- **Canonical Asset:** `eip155:1` / `0x808507121B80c02388fAd14726482e061B8da827`
- **Category / Tier:** `yield` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:50:22Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3APENDLEUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Pendle's Ethereum token contract is non-upgradeable, source-verified, with 18 decimals [E-c06cbbc9137a]. Deduplicated economics show a material gross-to-net TVL haircut, while CEX exit depth is thin beyond $250000 [E-fe765177a2bd]. Governance velocity is minimal.

### Verified Discrepancies & Risk Structure
- TVL: gross $996152892.00 [E-ddf89ebde83c]; excluded borrowed/staking/double-counted $224206164.00 [E-ddf89ebde83c]; net deduplicated $771946728.00 [E-ddf89ebde83c]; excluded share 22.5% [E-ddf89ebde83c]. Flag WARN/MEDIUM.
- Fees: 24h $11046.00 [E-f593fd414289]; 30d $550548.00 [E-f593fd414289]; annualized $6606576.00 [E-f593fd414289].
- Exit: mid $1.1775 [E-fe765177a2bd]; ±2% depth $647921.20 [E-fe765177a2bd]; sell impact 50k 26.0 bps [E-fe765177a2bd]; 250k 62.3 bps [E-fe765177a2bd]; 1m BOOK_EXHAUSTED [E-fe765177a2bd]; ELR 250k 0.9938 [E-fe765177a2bd].
- Code: 90d commits 1 [E-cc460e6d5d45]; substantive 1 [E-cc460e6d5d45]; unique authors 1 [E-

## Verified Deterministic Receipts

- [E-c06cbbc9137a] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545832:0xcfa10c429545`):
  - `block_number`: `26545832` [E-c06cbbc9137a]
  - `is_upgradeable_proxy`: `false` [E-c06cbbc9137a]
  - `proxy_standard`: `none` [E-c06cbbc9137a]
  - `sourcify_verified`: `true` [E-c06cbbc9137a]
  - `etherscan_v2_verified`: `true` [E-c06cbbc9137a]
  - `source_verified_any`: `true` [E-c06cbbc9137a]
  - `live_decimals`: `18` [E-c06cbbc9137a]
  - `contract_name`: `PENDLE` [E-c06cbbc9137a]
- [E-ddf89ebde83c] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:50:03Z`):
  - `gross_tvl_usd`: $996152892.00 [E-ddf89ebde83c]
  - `net_deduplicated_tvl_usd`: $771946728.00 [E-ddf89ebde83c]
  - `excluded_double_or_borrowed_tvl_usd`: $224206164.00 [E-ddf89ebde83c]
  - `excluded_tvl_pct`: 22.5% [E-ddf89ebde83c]
- [E-f593fd414289] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:50:03Z`):
  - `fees_24h_usd`: $11046.00 [E-f593fd414289]
  - `fees_30d_usd`: $550548.00 [E-f593fd414289]
  - `annualized_fees_usd`: $6606576.00 [E-f593fd414289]
- [E-fe765177a2bd] `exit_liquidity_audit.py` (`binance_depth:PENDLEUSDT`, pinned `2026-12-02T23:50:16Z`):
  - `mid_price_usd`: $1.1775 [E-fe765177a2bd]
  - `cex_depth_plus_minus_2pct_usd`: $647921.20 [E-fe765177a2bd]
  - `elr_probe_size_usd`: $250000 [E-fe765177a2bd]
  - `sell_impact_50k_bps`: 26.0 bps [E-fe765177a2bd]
  - `sell_impact_250k_bps`: 62.3 bps [E-fe765177a2bd]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-fe765177a2bd]
  - `executable_liquidity_ratio_250k`: `0.9938` [E-fe765177a2bd]
- [E-cc460e6d5d45] `github_governance_audit.py` (`github_commits:pendle-finance/pendle-core-v2-public`, pinned `2026-12-02T23:50:17Z`):
  - `commits_90d_total`: `1` [E-cc460e6d5d45]
  - `commits_90d_substantive`: `1` [E-cc460e6d5d45]
  - `unique_core_authors_90d`: `1` [E-cc460e6d5d45]
  - `commit_noise_pct`: 0.0% [E-cc460e6d5d45]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 22.5% of gross TVL ($996152892.00) sits in excluded borrowed/staking/double-counted buckets ($224206164.00); net deduplicated TVL is $771946728.00 [E-ddf89ebde83c].
