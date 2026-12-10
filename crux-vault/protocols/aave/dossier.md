# Crux Forensic Dossier: Aave (`aave`)

- **Canonical Asset:** `eip155:1` / `0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9`
- **Category / Tier:** `lending` / `major_evm`
- **Generated (UTC):** 2026-12-10T09:50:50Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AAAVEUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Aave's PoolInstance is an EIP-1967 upgradeable proxy (impl 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb) with admin=none, Sourcify-matched and Etherscan-verified [E-eb4b9007dab2]. Economics are inflated: 58.2% of gross TVL ($33270820267.00) is excluded borrowed/double-counted, leaving net $13892933858.00 [E-4d900fc23b23]. Revenue capture is thin at 22.5% of 30d fees ($84109066.00 → $18909968.00) [E-d517ac993ce8]. Governance is concentrated: top-3 Snapshot voters hold 97.6% (Nakamoto=1) [E-139f8d41b17b]. Code velocity is dormant: 0 commits in 90d [E-ee5bafa6aa70].

### Verified Discrepancies & Risk Structure
- FDV_DEPTH_MIRAGE: FDV $1470112841.00 against ±2% CEX depth $326360.49, ratio 4504.6x [E-65093737ce7a]. Sell impact 250k = 91.5 bps; 1m = BOOK_EXHAUSTED [E-65093737ce7a].
- Upgradeable proxy with admin=none leaves upgrade authority opaque [E-eb4b9007dab2].
- Governance concentration 97.6% on latest proposal [E-139f8d41b17b].
- Zero substantive commits 90d [E-ee5bafa6aa70].

### Key Monitoring Crux
Whether the admin-less proxy's implementation changes without a visible admin, and whether 97.6% voter concentration persists [E-eb4b9007dab2] [E-139f8d41b17b].

## Verified Deterministic Receipts

- [E-eb4b9007dab2] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26599012:0x830d94ea9be9`):
  - `block_number`: `26599012` [E-eb4b9007dab2]
  - `is_upgradeable_proxy`: `true` [E-eb4b9007dab2]
  - `proxy_standard`: `eip1967` [E-eb4b9007dab2]
  - `sourcify_verified`: `true` [E-eb4b9007dab2]
  - `etherscan_v2_verified`: `true` [E-eb4b9007dab2]
  - `source_verified_any`: `true` [E-eb4b9007dab2]
  - `live_decimals`: `18` [E-eb4b9007dab2]
  - `eip1967_implementation`: `0x4295Fe69b3e978Eb511e4558B4407AD871612fCb` [E-eb4b9007dab2]
  - `onchain_codehash`: `0xe334f592d8ff872871487568216f48dfbe98822bbf8c9c2ec55242db3a07028e` [E-eb4b9007dab2]
  - `contract_name`: `PoolInstance` [E-eb4b9007dab2]
  - `token_mechanics_trait`: `standard_erc20` [E-eb4b9007dab2]
- [E-4d900fc23b23] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-10T09:50:44Z`):
  - `gross_tvl_usd`: $33270820267.00 [E-4d900fc23b23]
  - `net_deduplicated_tvl_usd`: $13892933858.00 [E-4d900fc23b23]
  - `excluded_double_or_borrowed_tvl_usd`: $19377886409.00 [E-4d900fc23b23]
  - `excluded_tvl_pct`: 58.2% [E-4d900fc23b23]
  - `token_price_usd`: $91.9190 [E-4d900fc23b23]
  - `total_supply_normalized`: `16000000.00` [E-4d900fc23b23]
  - `fdv_usd`: $1470703306.40 [E-4d900fc23b23]
- [E-d517ac993ce8] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-10T09:50:44Z`):
  - `fees_24h_usd`: $1003488.00 [E-d517ac993ce8]
  - `fees_30d_usd`: $84109066.00 [E-d517ac993ce8]
  - `annualized_fees_usd`: $1009308792.00 [E-d517ac993ce8]
  - `revenue_24h_usd`: $217772.00 [E-d517ac993ce8]
  - `revenue_30d_usd`: $18909968.00 [E-d517ac993ce8]
  - `revenue_to_fees_pct`: 22.5% [E-d517ac993ce8]
- [E-65093737ce7a] `exit_liquidity_audit.py` (`binance_depth:AAVEUSDT`, pinned `2026-12-10T09:50:45Z`):
  - `mid_price_usd`: $91.9350 [E-65093737ce7a]
  - `cex_depth_plus_minus_2pct_usd`: $326360.49 [E-65093737ce7a]
  - `elr_probe_size_usd`: $250000 [E-65093737ce7a]
  - `sell_impact_50k_bps`: 9.5 bps [E-65093737ce7a]
  - `sell_impact_250k_bps`: 91.5 bps [E-65093737ce7a]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-65093737ce7a]
  - `executable_liquidity_ratio_250k`: `0.9908` [E-65093737ce7a]
  - `hl_mark_price_usd`: $91.8910 [E-65093737ce7a]
  - `hl_open_interest_usd`: $30774253.63 [E-65093737ce7a]
  - `hl_funding_8h_bps`: 0.76 bps [E-65093737ce7a]
  - `hl_day_volume_usd`: $13396211.12 [E-65093737ce7a]
  - `dex_sell_impact_50k_bps`: 8.2 bps [E-65093737ce7a]
  - `dex_quote_venue`: `kyberswap_ethereum` [E-65093737ce7a]
  - `dex_sell_impact_250k_bps`: 10.2 bps [E-65093737ce7a]
  - `dex_top_pool_liquidity_usd`: $4079180.69 [E-65093737ce7a]
  - `dex_top_pool_vol_24h_usd`: $1813723.12 [E-65093737ce7a]
  - `fdv_usd`: $1470112841.00 [E-65093737ce7a]
  - `dex_vol_to_liquidity_ratio`: `0.44` [E-65093737ce7a]
  - `fdv_to_depth_2pct_ratio`: `4504.6` [E-65093737ce7a]
- [E-ee5bafa6aa70] `github_governance_audit.py` (`github_commits:aave-dao/aave-v3-origin`, pinned `2026-12-10T09:50:46Z`):
  - `commits_90d_total`: `0` [E-ee5bafa6aa70]
  - `commits_90d_substantive`: `0` [E-ee5bafa6aa70]
  - `unique_core_authors_90d`: `0` [E-ee5bafa6aa70]
  - `commit_noise_pct`: 0.0% [E-ee5bafa6aa70]
- [E-139f8d41b17b] `github_governance_audit.py` (`snapshot_graphql:aavedao.eth`, pinned `2026-12-10T09:50:46Z`):
  - `recent_proposals_checked`: `5` [E-139f8d41b17b]
  - `latest_proposal_votes`: `51` [E-139f8d41b17b]
  - `latest_proposal_state`: `active` [E-139f8d41b17b]
  - `snapshot_top3_voter_pct`: 97.6% [E-139f8d41b17b]
  - `snapshot_nakamoto_coeff`: `1` [E-139f8d41b17b]
  - `discourse_host`: `governance.aave.com` [E-139f8d41b17b]
  - `discourse_recent_topics`: `5` [E-139f8d41b17b]
  - `discourse_latest_topic_posts`: `6` [E-139f8d41b17b]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 (eip1967) delegates to impl=0x4295Fe69b3e978Eb511e4558B4407AD871612fCb admin=none (sourcify=match, etherscan_v2=verified, contract=PoolInstance) at block 26599012 [E-eb4b9007dab2].
- **WARN (MEDIUM)** `economics_tvl`: 58.2% of gross TVL ($33270820267.00) sits in excluded borrowed/staking/double-counted buckets ($19377886409.00); net deduplicated TVL is $13892933858.00 [E-4d900fc23b23].
- **WARN (MEDIUM)** `economics_tvl`: LOW_REVENUE_CAPTURE: Only 22.5% of 30d gross fees ($84109066.00) accrued as protocol revenue ($18909968.00) [E-d517ac993ce8].
- **WARN (MEDIUM)** `exit_liquidity`: FDV_DEPTH_MIRAGE: Paper FDV ($1470112841.00) is 4504.6x executable +-2% CEX depth ($326360.49) [E-65093737ce7a].
- **WARN (HIGH)** `github_gov`: GOVERNANCE_CONCENTRATION: Top 3 Snapshot voters controlled 97.6% of voting power (Nakamoto coefficient=1) on latest proposal [E-139f8d41b17b].
