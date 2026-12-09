# Crux Forensic Dossier: Uniswap (`uniswap`)

- **Canonical Asset:** `eip155:1` / `0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984`
- **Category / Tier:** `dex` / `major_evm`
- **Generated (UTC):** 2026-12-02T23:49:50Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AUNIUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
- UNI contract is non-upgradeable, no proxy standard, source-verified on Sourcify and Etherscan [E-a0f444a64aa0].
- Deduplicated TVL equals gross at $2906080667.00 [E-add30211d48a]; excluded_tvl_pct 0.0% [E-add30211d48a].

### Verified Discrepancies & Risk Structure
- Fees: 24h $1867421.00 [E-72a6707c0e6a]; 30d $53451336.28 [E-72a6707c0e6a]; annualized $641416035.36 [E-72a6707c0e6a].
- Exit liquidity: mid $4.7415 [E-bf195e883120]; sell impact 250k 18.2 bps [E-bf195e883120]; 1m 107.1 bps [E-bf195e883120]; ELR 250k 0.9982 [E-bf195e883120].
- Code velocity: commits_90d_total 1, substantive 1, unique authors 1 [E-88192eb0333c]; commit_noise_pct 0.0% [E-88192eb0333c].
- Governance: 5 proposals checked, latest 136 votes [E-5e8f0b703203].
- No deterministic discrepancy flags raised.

### Key Monitoring Crux
- Structural tension: single-author v4-core maintenance [E-88192eb0333c] against thin governance participation of 136 votes [E-5e8f0b703203].
- Depth thins sharply beyond 250k: 18.2 bps to 107.1 bps [E-bf195e883120] despite $1231230.24 ±2% depth [E-bf195e883120].

## Verified Deterministic Receipts

- [E-a0f444a64aa0] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545830:0xad38be8722e0`):
  - `block_number`: `26545830` [E-a0f444a64aa0]
  - `is_upgradeable_proxy`: `false` [E-a0f444a64aa0]
  - `proxy_standard`: `none` [E-a0f444a64aa0]
  - `sourcify_verified`: `true` [E-a0f444a64aa0]
  - `etherscan_v2_verified`: `true` [E-a0f444a64aa0]
  - `source_verified_any`: `true` [E-a0f444a64aa0]
  - `live_decimals`: `18` [E-a0f444a64aa0]
  - `contract_name`: `Uni` [E-a0f444a64aa0]
- [E-add30211d48a] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:49:43Z`):
  - `gross_tvl_usd`: $2906080667.00 [E-add30211d48a]
  - `net_deduplicated_tvl_usd`: $2906080667.00 [E-add30211d48a]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-add30211d48a]
  - `excluded_tvl_pct`: 0.0% [E-add30211d48a]
- [E-72a6707c0e6a] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:49:43Z`):
  - `fees_24h_usd`: $1867421.00 [E-72a6707c0e6a]
  - `fees_30d_usd`: $53451336.28 [E-72a6707c0e6a]
  - `annualized_fees_usd`: $641416035.36 [E-72a6707c0e6a]
- [E-bf195e883120] `exit_liquidity_audit.py` (`binance_depth:UNIUSDT`, pinned `2026-12-02T23:49:45Z`):
  - `mid_price_usd`: $4.7415 [E-bf195e883120]
  - `cex_depth_plus_minus_2pct_usd`: $1231230.24 [E-bf195e883120]
  - `elr_probe_size_usd`: $250000 [E-bf195e883120]
  - `sell_impact_50k_bps`: 4.9 bps [E-bf195e883120]
  - `sell_impact_250k_bps`: 18.2 bps [E-bf195e883120]
  - `sell_impact_1m_bps`: 107.1 bps [E-bf195e883120]
  - `executable_liquidity_ratio_250k`: `0.9982` [E-bf195e883120]
- [E-88192eb0333c] `github_governance_audit.py` (`github_commits:Uniswap/v4-core`, pinned `2026-12-02T23:49:45Z`):
  - `commits_90d_total`: `1` [E-88192eb0333c]
  - `commits_90d_substantive`: `1` [E-88192eb0333c]
  - `unique_core_authors_90d`: `1` [E-88192eb0333c]
  - `commit_noise_pct`: 0.0% [E-88192eb0333c]
- [E-5e8f0b703203] `github_governance_audit.py` (`snapshot_graphql:uniswapgovernance.eth`, pinned `2026-12-02T23:49:45Z`):
  - `recent_proposals_checked`: `5` [E-5e8f0b703203]
  - `latest_proposal_votes`: `136` [E-5e8f0b703203]

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
