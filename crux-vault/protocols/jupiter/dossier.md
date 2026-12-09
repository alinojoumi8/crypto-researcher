# Crux Forensic Dossier: Jupiter (`jupiter`)

- **Canonical Asset:** `solana:mainnet-beta` / `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`
- **Category / Tier:** `dex_aggregator` / `solana`
- **Generated (UTC):** 2026-12-02T23:51:40Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AJUPUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
JUP (solana:mainnet-beta / JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN) shows mint authority inactive, freeze authority inactive, 0 extensions, 6 live decimals [E-9fc957d1d0f1]. Token-level control plane is effectively renounced.

### Verified Discrepancies & Risk Structure
- TVL: gross $3446671119.40 vs net deduplicated $1546704197.36; excluded borrowed/double-counted $1899966922.04, i.e. 55.1% [E-46d9e5c3a7d4].
- Fees: 24h $396299.00, 30d $21789673.65, annualized $261476083.80 [E-70397e1f714b].
- Exit liquidity: mid $0.2290, ±2% CEX depth $205375.55, sell impact 50k 26.5 bps, 250k 284.1 bps, 1m BOOK_EXHAUSTED, ELR 250k 0.9716 [E-fec40c588ea3].
- Code velocity: 0 commits 90d, 0 substantive, 0 core authors, 0.0% noise [E-e43d8d23d9a3].

### Key Monitoring Crux
The dominant structural risk is the 55.1% excluded TVL share [E-46d9e5c3a7d4] combined with thin depth: 250k sell impact of 284.1 bps and 1m book exhaustion [E-fec40c588ea3]. Persistent 0 commits 90d [E-e43d8d23d9a3] implies static code while economics remain concentrated.

## Verified Deterministic Receipts

- [E-9fc957d1d0f1] `solana_mint_authority_audit.py` (`solana_jsonrpc:mainnet.helius-rpc.com`, pinned `slot:476759307`):
  - `solana_slot`: `476759307` [E-9fc957d1d0f1]
  - `is_token_2022`: `false` [E-9fc957d1d0f1]
  - `mint_authority_active`: `false` [E-9fc957d1d0f1]
  - `freeze_authority_active`: `false` [E-9fc957d1d0f1]
  - `extension_count`: `0` [E-9fc957d1d0f1]
  - `live_decimals`: `6` [E-9fc957d1d0f1]
- [E-46d9e5c3a7d4] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:50:48Z`):
  - `gross_tvl_usd`: $3446671119.40 [E-46d9e5c3a7d4]
  - `net_deduplicated_tvl_usd`: $1546704197.36 [E-46d9e5c3a7d4]
  - `excluded_double_or_borrowed_tvl_usd`: $1899966922.04 [E-46d9e5c3a7d4]
  - `excluded_tvl_pct`: 55.1% [E-46d9e5c3a7d4]
- [E-70397e1f714b] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:50:48Z`):
  - `fees_24h_usd`: $396299.00 [E-70397e1f714b]
  - `fees_30d_usd`: $21789673.65 [E-70397e1f714b]
  - `annualized_fees_usd`: $261476083.80 [E-70397e1f714b]
- [E-fec40c588ea3] `exit_liquidity_audit.py` (`binance_depth:JUPUSDT`, pinned `2026-12-02T23:51:37Z`):
  - `mid_price_usd`: $0.2290 [E-fec40c588ea3]
  - `cex_depth_plus_minus_2pct_usd`: $205375.55 [E-fec40c588ea3]
  - `elr_probe_size_usd`: $250000 [E-fec40c588ea3]
  - `sell_impact_50k_bps`: 26.5 bps [E-fec40c588ea3]
  - `sell_impact_250k_bps`: 284.1 bps [E-fec40c588ea3]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-fec40c588ea3]
  - `executable_liquidity_ratio_250k`: `0.9716` [E-fec40c588ea3]
- [E-e43d8d23d9a3] `github_governance_audit.py` (`github_commits:jup-ag/jupiter-quote-api-node`, pinned `2026-12-02T23:51:37Z`):
  - `commits_90d_total`: `0` [E-e43d8d23d9a3]
  - `commits_90d_substantive`: `0` [E-e43d8d23d9a3]
  - `unique_core_authors_90d`: `0` [E-e43d8d23d9a3]
  - `commit_noise_pct`: 0.0% [E-e43d8d23d9a3]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 55.1% of gross TVL ($3446671119.40) sits in excluded borrowed/staking/double-counted buckets ($1899966922.04); net deduplicated TVL is $1546704197.36 [E-46d9e5c3a7d4].
