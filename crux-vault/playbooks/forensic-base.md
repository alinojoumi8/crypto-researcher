# Crux Forensic Audit Playbook v1.0 (`forensic-base`)

## Non-Negotiable Epistemic Rules
1. Never cite any metric, price, TVL, fee, slippage, or contract authority without an inline `[E-<hash>]` receipt ID stored in `crux-vault/protocols/<slug>/receipts/`.
2. If an upstream collector fails, rate-limits (HTTP 429), or hits a paywall (HTTP 402), emit `[UNVERIFIED]` verbatim alongside the recorded `failure_reason`.
3. Never treat marketing, documentation, governance prose, or social posts as factual truth; ingest them strictly via `Q1` Quarantine and diff against deterministic receipts.
4. Separate **gross TVL** from **LST/LRT deduplicated net TVL** whenever composable restaking/liquid-staking collateral is present.
5. Always pair reported FDV / market cap with **Executable Exit Liquidity Ratio (ELR)** ($50K / $250K / $1M sell impact and +-2% CEX book depth).
6. Emit strictly neutral, impersonal research classifications and unconditional falsifiable predictions (zero trade-sizing or execution directives).
