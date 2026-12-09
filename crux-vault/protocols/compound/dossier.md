# Crux Forensic Dossier: Compound (`compound`)

- **Canonical Asset:** `eip155:1` / `0xc00e94Cb662C3520282E6f5717214004A7f26888`
- **Category / Tier:** `lending` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:32Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3ACOMPUSDT&tf=4h

## Verified Deterministic Receipts

- [E-985862ef3f79] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-985862ef3f79]
  - `is_upgradeable_proxy`: `false` [E-985862ef3f79]
  - `proxy_standard`: `none` [E-985862ef3f79]
  - `sourcify_verified`: `true` [E-985862ef3f79]
  - `etherscan_v2_verified`: `true` [E-985862ef3f79]
  - `source_verified_any`: `true` [E-985862ef3f79]
  - `live_decimals`: `18` [E-985862ef3f79]
  - `contract_name`: `Comp` [E-985862ef3f79]
- [E-f168332a3629] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:31Z`):
  - `gross_tvl_usd`: $1827220376.00 [E-f168332a3629]
  - `net_deduplicated_tvl_usd`: $999300824.00 [E-f168332a3629]
  - `excluded_double_or_borrowed_tvl_usd`: $827919552.00 [E-f168332a3629]
  - `excluded_tvl_pct`: 45.3% [E-f168332a3629]
- [E-094ae891778a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:31Z`):
  - `fees_24h_usd`: $35133.00 [E-094ae891778a]
  - `fees_30d_usd`: $1853803.00 [E-094ae891778a]
  - `annualized_fees_usd`: $22245636.00 [E-094ae891778a]
- [E-b0cbb722c444] `exit_liquidity_audit.py` (`binance_depth:COMPUSDT`, pinned `2026-12-09T04:49:31Z`):
  - `mid_price_usd`: $11.0300 [E-b0cbb722c444]
  - `cex_depth_plus_minus_2pct_usd`: $195399.41 [E-b0cbb722c444]
  - `elr_probe_size_usd`: $250000 [E-b0cbb722c444]
  - `sell_impact_50k_bps`: 73.4 bps [E-b0cbb722c444]
  - `sell_impact_250k_bps`: `BOOK_EXHAUSTED` [E-b0cbb722c444]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-b0cbb722c444]
  - `executable_liquidity_ratio_250k`: `0.0000` [E-b0cbb722c444]
- [E-42dfcdc55302] `github_governance_audit.py` (`github_commits:compound-finance/comet`, pinned `2026-12-09T04:49:32Z`):
  - `commits_90d_total`: `0` [E-42dfcdc55302]
  - `commits_90d_substantive`: `0` [E-42dfcdc55302]
  - `unique_core_authors_90d`: `0` [E-42dfcdc55302]
  - `commit_noise_pct`: 0.0% [E-42dfcdc55302]
- [E-16367aced827] `github_governance_audit.py` (`snapshot_graphql:comp-vote.eth`, pinned `2026-12-09T04:49:32Z`):
  - `recent_proposals_checked`: `5` [E-16367aced827]
  - `latest_proposal_votes`: `2` [E-16367aced827]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `economics_tvl`: 45.3% of gross TVL ($1827220376.00) sits in excluded borrowed/staking/double-counted buckets ($827919552.00); net deduplicated TVL is $999300824.00 [E-f168332a3629].
- **CONTRADICTION (HIGH)** `exit_liquidity`: Thin exit liquidity on binance_depth:COMPUSDT: $250K sell impact is BOOK_EXHAUSTED bps (ELR=0.0000, +-2% depth=$195399.41) [E-b0cbb722c444].
