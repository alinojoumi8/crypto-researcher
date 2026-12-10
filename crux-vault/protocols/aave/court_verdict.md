# Crux Adversarial Court Verdict: Aave (`aave`)

- **Generated (UTC):** 2026-12-10T09:49:21Z
- **Blind Benches (No Cross-Talk):** `deepseek-v4-1-flash-uncensored` (Blue Gate D1: `True`, Red Gate D1: `True`)
- **Stage 2 Quant Supplement:** `C-a3d8912b91be`
- **Cross-Model Judge (Distinct Family):** `glm-5-3-flash-uncensored` (Gate D2: `True`)
- **Forecast Contract:** `CRUX-2026-12-6205` (`3` cruxes)
- **Wall Time / Est. Inference Cost:** `22.8s` / `$0.0109` [UNVERIFIED]
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AAAVEUSDT&tf=4h

### Consensus Verified Facts

- Control plane: EIP-1967 upgradeable proxy 0x87870Bca... delegates to impl 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb (PoolInstance, 18 decimals, admin=none), dual-verified via Sourcify and Etherscan v2 at block 26599003 [E-6d43d96178c5].
- Deduplicated economics: gross TVL $33270820267.00, excluded double/borrowed $19377886409.00 (58.2%), net deduplicated TVL $13892933858.00 [E-5ed880888925].
- Fee engine: 24h fees $1003488.00, 30d fees $84109066.00, annualized $1009308792.00; 30d revenue $18909968.00 at 22.5% revenue-to-fees [E-1795903320b1].
- Exit liquidity: mid price $91.9350; ±2% CEX depth $336444.31; 250k sell impact 80.7 bps CEX vs 13.0 bps DEX (kyberswap_ethereum); 1m probe BOOK_EXHAUSTED; FDV-to-depth ratio 4369.6x [E-c0011ae8ff43].
- Governance telemetry: 90d commits total/substantive/authors all 0 [E-8bc1bac5031e]; Snapshot proposals checked 0, latest votes 0; 5 recent Discourse topics [E-8cc7c65b7f92].

### Unresolved Empirical Cruxes (Disagree-or-Commit)

- Zero-commit/zero-proposal readings: artifact of scraper scope vs. genuine dormancy — Blue treats Discourse activity (5 topics) as live governance signal; Red notes both quantitative channels returned zeros [E-8bc1bac5031e][E-8cc7c65b7f92].
- Interpretation of 22.5% revenue capture: healthy risk-adjusted spread vs. weak value accrual [E-1795903320b1].
- Whether 80.7 bps CEX impact signals structural thinness given superior DEX depth [E-c0011ae8ff43].
- README/Discourse narrative claims remain [UNVERIFIED].

### Falsifiable 30-Day Resolution Watch

- Re-run commit/proposal scrapers with widened window to resolve the zero-activity crux [E-8bc1bac5031e][E-8cc7c65b7f92].
- Track whether net TVL $13892933858.00 and 22.5% capture hold [E-5ed880888925][E-1795903320b1].
- Monitor ±2% depth $336444.31 for mean-reversion or further thinning [E-c0011ae8ff43].

---

### Blue Bench (Receipt-Backed Upside Case)

Control plane is dual-source verified: eip1967 proxy 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 delegates to impl 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb, sourcify=match and etherscan_v2=verified, 18 decimals [E-6d43d96178c5].

Deduplicated economics: net TVL $13892933858.00 against gross $33270820267.00, with 58.2% excluded as borrowed/double-counted [E-5ed880888925]. Fee engine runs $1003488.00 in 24h and $84109066.00 over 30d, annualizing to $1009308792.00, with $18909968.00 30d revenue at 22.5% revenue-to-fees [E-1795903320b1].

Executable exit: 250k sell impact is 80.7 bps on CEX versus 13.0 bps on kyberswap_ethereum, whose top pool holds $4079180.69 at dex_vol_to_liquidity_ratio 0.45; executable_liquidity_ratio_250k is 0.9919 [E-c0011ae8ff43]. Perp open interest $30769921.99 at 0.79 bps funding [E-c0011ae8ff43].

Governance: 5 recent discourse topics [E-8cc7c65b7f92]; commits_90d_total 0 [E-8bc1bac5031e].

### Red Bench (Receipt-Backed Forensic Skeptic Case)

Control plane: EIP-1967 upgradeable proxy 0x87870Bca... delegates to impl 0x4295Fe...; admin=none, verified at block 26599003 [E-6d43d96178c5].

Economics: gross TVL $33270820267.00, excluded $19377886409.00 = 58.2%; net deduplicated $13892933858.00 [E-5ed880888925]. Revenue capture 22.5% of 30d fees $84109066.00 -> $18909968.00 [E-1795903320b1].

Exit: FDV $1470112841.00 vs ±2% CEX depth $336444.31 = 4369.6x [E-c0011ae8ff43]. 250k sell impact 80.7 bps CEX, 13.0 bps DEX; 1m BOOK_EXHAUSTED [E-c0011ae8ff43].

Governance/code: 90d commits 0, substantive 0, authors 0 [E-8bc1bac5031e]; recent proposals checked 0, latest votes 0 [E-8cc7c65b7f92]. Narrative claims [UNVERIFIED].
