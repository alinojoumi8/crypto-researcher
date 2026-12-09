# Crux Forensic Dossier: Ethena (`ethena`)

- **Canonical Asset:** `eip155:1` / `0x57e114B691Db790C35207b2e685D4A43181e6061`
- **Category / Tier:** `synthetic_dollar` / `high_complexity`
- **Generated (UTC):** 2026-12-02T23:52:44Z
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AENAUSDT&tf=4h
- **Forensic Synthesis Model:** `deepseek-v4-1-flash-uncensored` (Gate D2 Verified)

## AI Forensic Synthesis (Gate D2 Verified)

### Executive Forensic Takeaway
Ethena's StakedUSDeV2 is a non-upgradeable, source-verified contract [E-5b3e1a05c722]. Deduplicated TVL equals gross TVL at $5122697006.81 [E-8b2befd2a0c4]. Annualized fees are $237270355.32 [E-aa932a5be300]. Exit liquidity shows 250k sell impact of 22.6 bps [E-f47fbb420c42].

### Verified Discrepancies & Risk Structure
- No deterministic discrepancy flags; excluded double/borrowed TVL is $0.00 and excluded TVL is 0.0% [E-8b2befd2a0c4].
- 24h fees are $27321.00 versus 30d fees of $19772529.61 [E-aa932a5be300].
- Mid price is $0.1048; CEX depth ±2% is $1495076.66; sell impact is 13.1 bps at 50k and 119.4 bps at 1m; ELR at 250k is 0.9977 [E-f47fbb420c42].
- Governance/code velocity receipt is UNVERIFIED

## Verified Deterministic Receipts

- [E-5b3e1a05c722] `evm_proxy_admin_audit.py` (`evm_jsonrpc:ethereum-rpc.publicnode.com+sourcify_v2+etherscan_v2`, pinned `26545844:0x70cee896c78e`):
  - `block_number`: `26545844` [E-5b3e1a05c722]
  - `is_upgradeable_proxy`: `false` [E-5b3e1a05c722]
  - `proxy_standard`: `none` [E-5b3e1a05c722]
  - `sourcify_verified`: `true` [E-5b3e1a05c722]
  - `etherscan_v2_verified`: `true` [E-5b3e1a05c722]
  - `source_verified_any`: `true` [E-5b3e1a05c722]
  - `live_decimals`: `18` [E-5b3e1a05c722]
  - `contract_name`: `StakedUSDeV2` [E-5b3e1a05c722]
- [E-8b2befd2a0c4] `protocol_economics_audit.py` (`defillama_free:protocol`, pinned `2026-12-02T23:52:33Z`):
  - `gross_tvl_usd`: $5122697006.81 [E-8b2befd2a0c4]
  - `net_deduplicated_tvl_usd`: $5122697006.81 [E-8b2befd2a0c4]
  - `excluded_double_or_borrowed_tvl_usd`: $0.00 [E-8b2befd2a0c4]
  - `excluded_tvl_pct`: 0.0% [E-8b2befd2a0c4]
- [E-aa932a5be300] `protocol_economics_audit.py` (`defillama_free:summary_fees`, pinned `2026-12-02T23:52:33Z`):
  - `fees_24h_usd`: $27321.00 [E-aa932a5be300]
  - `fees_30d_usd`: $19772529.61 [E-aa932a5be300]
  - `annualized_fees_usd`: $237270355.32 [E-aa932a5be300]
- [E-f47fbb420c42] `exit_liquidity_audit.py` (`binance_depth:ENAUSDT`, pinned `2026-12-02T23:52:38Z`):
  - `mid_price_usd`: $0.1048 [E-f47fbb420c42]
  - `cex_depth_plus_minus_2pct_usd`: $1495076.66 [E-f47fbb420c42]
  - `elr_probe_size_usd`: $250000 [E-f47fbb420c42]
  - `sell_impact_50k_bps`: 13.1 bps [E-f47fbb420c42]
  - `sell_impact_250k_bps`: 22.6 bps [E-f47fbb420c42]
  - `sell_impact_1m_bps`: 119.4 bps [E-f47fbb420c42]
  - `executable_liquidity_ratio_250k`: `0.9977` [E-f47fbb420c42]
- [E-66d7fa786faa] `github_governance_audit.py` (`github_commits:ethena-labs/code4rena-contest`): [UNVERIFIED] — GitHub API returned HTTP 404

## Surfaced Discrepancies & Risk Flags

- No deterministic contradictions surfaced across executed verifiers.
