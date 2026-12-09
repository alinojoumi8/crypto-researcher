# Crux Adversarial Court Verdict: Aave (`aave`)

- **Generated (UTC):** 2026-12-03T00:57:46Z
- **Blind Benches (No Cross-Talk):** `deepseek-v4-1-flash-uncensored` (Blue Gate D1: `True`, Red Gate D1: `True`)
- **Cross-Model Judge (Distinct Family):** `glm-5-3-flash-uncensored` (Gate D2: `True`)
- **Wall Time / Est. Inference Cost:** `22.2s` / `$0.0119` [UNVERIFIED]
- **Visual Chart Verification (Tradoor Deep-Link):** https://tradoorterminal.com/?market=binance-perp%3AAAVEUSDT&tf=4h

### Consensus Verified Facts

- Control plane: eip1967 upgradeable proxy 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 delegates to impl 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb (PoolInstance), sourcify + etherscan_v2 verified, 18 decimals, admin=none, at block 26546168 [E-4ac4e4e6bcd6].
- Economics: gross TVL $38602262853.00; excluded double/borrowed $22786994627.00 (59.0%); net deduplicated TVL $15815268226.00 [E-6e9805cf023a].
- Fees: 24h $3064738.00; 30d $45546310.00; annualized $546555720.00 [E-5894aec291d6].
- Exit liquidity: mid $94.8850; ±2% depth $428176.75; sell impact 8.7 bps at 50k, 42.3 bps at 250k, 1m BOOK_EXHAUSTED; ELR 250k = 0.9958 [E-acef4eb11e28].
- Code/governance telemetry: 90d commits 1 (substantive 1, authors 1, noise 0.0%) [E-b0d919da232d]; Snapshot proposals checked 0, latest votes 0 [E-d9a18704ec11].

### Unresolved Empirical Cruxes (Disagree-or-Commit)

- Admin=none on an upgradeable proxy: benign (immutable/timelocked pattern) vs. unaccountable upgrade path — receipt records admin only as "none" [E-4ac4e4e6bcd6].
- Governance signal: 0 proposals / 0 votes read as dormancy (Red) vs. sampling artifact (Blue) [E-d9a18704ec11].
- Single-commit/author 90d window: maturity vs. stagnation [E-b0d919da232d].
- Mandate token address 0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9 differs from audited pool proxy — token-contract control plane itself remains [UNVERIFIED].

### Falsifiable 30-Day Resolution Watch

- Re-pull proxy admin slot; confirm whether admin resolves to timelock/ACLManager [E-4ac4e4e6bcd6].
- Re-query Snapshot with widened proposal count [E-d9a18704ec11].
- Re-run commit window for author diversity [E-b0d919da232d].
- Verify AAVE token contract directly [UNVERIFIED].

---

### Blue Bench (Receipt-Backed Upside Case)

Control plane is verified, not opaque: eip1967 proxy 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 delegates to impl 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb, sourcify and etherscan_v2 both matching, 18 decimals [E-4ac4e4e6bcd6].

Economics survive deduplication: net TVL $15815268226.00 versus gross $38602262853.00, with 59.0% excluded as borrowed/double-counted [E-6e9805cf023a]. Fee flow is real: annualized $546555720.00, 30d $45546310.00, 24h $3064738.00 [E-5894aec291d6].

Exit liquidity is executable: a $250000 probe clears at 42.3 bps impact with executable_liquidity_ratio_250k of 0.9958 at mid $94.8850 [E-acef4eb11e28].

Code velocity is low-noise: 1 substantive commit in 90d, 0.0% noise, 1 core author [E-b0d919da232d]; snapshot governance shows 0 proposals checked [E-d9a18704ec11].

### Red Bench (Receipt-Backed Forensic Skeptic Case)
Proxy control: PoolInstance at 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 is eip1967 upgradeable, implementation 0x4295Fe69b3e978Eb511e4558B4407AD871612fCb; admin=none, verified at block 26546168 [E-4ac4e4e6bcd6]. Upgradeability without visible admin is a control-plane risk.

Economics: gross TVL $38602262853.00, excluded borrowed/double-counted $22786994627.00, net deduplicated $15815268226.00; excluded share 59.0% [E-6e9805cf023a]. Fees: 24h $3064738.00, 30d $45546310.00, annualized $546555720.00 [E-5894aec291d6].

Exit: mid $94.8850; ±2% depth $428176.75; 50k sell impact 8.7 bps, 250k 42.3 bps, 1m BOOK_EXHAUSTED; ELR 250k 0.9958 [E-acef4eb11e28].

Governance/code: 90d commits 1, substantive 1, authors 1, noise 0.0% [E-b0d919da232d]; Snapshot proposals checked 0, latest votes 0 [E-d9a18704ec11].
