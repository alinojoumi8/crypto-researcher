# Crux Forensic Dossier: Morpho (`morpho`)

- **Canonical Asset:** `eip155:1` / `0x58D97B57BB95320F9a05dC918Aef65434969c2B2`
- **Category / Tier:** `lending` / `major_evm`
- **Generated (UTC):** 2026-12-09T04:49:38Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AMORPHOUSDT&tf=4h

## Verified Deterministic Receipts

- [E-a2481dc608b2] `evm_proxy_admin_audit.py` (`evm_jsonrpc:eth-mainnet.g.alchemy.com+sourcify_v2+etherscan_v2`, pinned `26590352:0xaa9dd5bcd015`):
  - `block_number`: `26590352` [E-a2481dc608b2]
  - `is_upgradeable_proxy`: `true` [E-a2481dc608b2]
  - `proxy_standard`: `eip1967` [E-a2481dc608b2]
  - `sourcify_verified`: `true` [E-a2481dc608b2]
  - `etherscan_v2_verified`: `true` [E-a2481dc608b2]
  - `source_verified_any`: `true` [E-a2481dc608b2]
  - `live_decimals`: `18` [E-a2481dc608b2]
  - `eip1967_implementation`: `0x4364fd2371b6318159366abFA51f190df5C24852` [E-a2481dc608b2]
  - `contract_name`: `MorphoTokenEthereum` [E-a2481dc608b2]
- [E-c1fce774fbf0] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-09T04:49:31Z`):
  - `gross_tvl_usd`: $16183217431.00 [E-c1fce774fbf0]
  - `net_deduplicated_tvl_usd`: $8330801607.00 [E-c1fce774fbf0]
  - `excluded_double_or_borrowed_tvl_usd`: $7852415824.00 [E-c1fce774fbf0]
  - `excluded_tvl_pct`: 48.5% [E-c1fce774fbf0]
- [E-e9ff11ded0c1] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-09T04:49:31Z`):
  - `fees_24h_usd`: $497799.00 [E-e9ff11ded0c1]
  - `fees_30d_usd`: $52372879.62 [E-e9ff11ded0c1]
  - `annualized_fees_usd`: $628474555.44 [E-e9ff11ded0c1]
- [E-cdf1313e62d3] `exit_liquidity_audit.py` (`binance_depth:MORPHOUSDT`, pinned `2026-12-09T04:49:37Z`):
  - `mid_price_usd`: $1.2105 [E-cdf1313e62d3]
  - `cex_depth_plus_minus_2pct_usd`: $372170.61 [E-cdf1313e62d3]
  - `elr_probe_size_usd`: $250000 [E-cdf1313e62d3]
  - `sell_impact_50k_bps`: 24.8 bps [E-cdf1313e62d3]
  - `sell_impact_250k_bps`: 168.7 bps [E-cdf1313e62d3]
  - `sell_impact_1m_bps`: `BOOK_EXHAUSTED` [E-cdf1313e62d3]
  - `executable_liquidity_ratio_250k`: `0.9831` [E-cdf1313e62d3]
- [E-dc288463d41f] `github_governance_audit.py` (`github_commits:morpho-org/morpho-blue`, pinned `2026-12-09T04:49:38Z`):
  - `commits_90d_total`: `100` [E-dc288463d41f]
  - `commits_90d_substantive`: `77` [E-dc288463d41f]
  - `unique_core_authors_90d`: `4` [E-dc288463d41f]
  - `commit_noise_pct`: 23.0% [E-dc288463d41f]
- [E-d9ec30bf61a3] `github_governance_audit.py` (`snapshot_graphql:morpho.eth`, pinned `2026-12-09T04:49:38Z`):
  - `recent_proposals_checked`: `5` [E-d9ec30bf61a3]
  - `latest_proposal_votes`: `13` [E-d9ec30bf61a3]

## Surfaced Discrepancies & Risk Flags

- **WARN (MEDIUM)** `admin_proxy`: UPGRADEABLE_PROXY_DETECTED: 0x58D97B57BB95320F9a05dC918Aef65434969c2B2 (eip1967) delegates to impl=0x4364fd2371b6318159366abFA51f190df5C24852 admin=none (sourcify=exact_match, etherscan_v2=verified, contract=MorphoTokenEthereum) at block 26590352 [E-a2481dc608b2].
- **WARN (MEDIUM)** `economics_tvl`: 48.5% of gross TVL ($16183217431.00) sits in excluded borrowed/staking/double-counted buckets ($7852415824.00); net deduplicated TVL is $8330801607.00 [E-c1fce774fbf0].
