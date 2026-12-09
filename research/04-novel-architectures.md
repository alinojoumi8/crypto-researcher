# Novel Architectures for an Autonomous Crypto Researcher

> **Owner:** `novel-architect`  
> **Scope:** Paradigm synthesis (2025–2026), 5 deeply designed novel architectural concepts, comparative scoring rubric, strawman #1 system design & roadmap, and decoupled interoperability model with `tradoor-terminal/tradoor`.  
> **Date:** December 2026

---

## 1. Executive Summary & Architectural Thesis

The 2023–2025 generation of "AI crypto researchers" — wrappers built around **LLM + vector RAG + crypto news/CT scraping + prose markdown summaries** — is structurally broken and already commoditized. Those systems fail real traders and funds for five compounding reasons:

1. **Unfalsifiable prose:** They generate eloquent bullish essays with no explicit kill-switches, numeric probability estimates, or outcome accounting.
2. **Narrative regurgitation:** Scraping Crypto Twitter (CT), whitepapers, and governance marketing without verifying on-chain state or bytecode simply amplifies paid shills and founder spin.
3. **LLM arithmetic hallucination:** Asking an LLM to reason over TVL, FDV, unlock schedules, and funding rates in prose produces silent unit, decimal, and compounding errors.
4. **Stateless amnesia:** Every query starts from scratch, re-deriving basic protocol structure while missing *what changed since last week*.
5. **Sycophantic single-pass bias (or bloated multi-agent theater):** Single prompts agree with user framing; naive multi-agent "Bull vs. Bear" chatrooms suffer from the *deliberation tax* — high latency, 5–10× token burn, and polite convergence into mushy middle-ground summaries.

**Headline Architectural Recommendation:**  
Build **Crux** (Concept 5) — a **Composable Living Forensic Researcher with an Epistemic Ratchet**, paired with `tradoor-terminal/tradoor` strictly as a **decoupled Market-Microstructure & Execution-Validation Sidecar** (never a monolith fork).

Instead of bolting four heavy frameworks together, **Crux** collapses the four highest-leverage 2025–2026 paradigms into **one unified artifact chain**:

```text
Deterministic Evidence Receipt (E#)
   ──► Bi-Temporal Protocol Wiki Patch (Git + SQLite/DuckDB)
          ──► Receipt-Gated Blind Red/Blue Crux Audit (triggered only on materiality)
                 ──► Hash-Locked Falsifiable ThesisContract (Invalidation Triggers + Brier Ledger)
                        ──► Automated Post-Mortem & Playbook Git-Ratchet
```

Every factual number must trace to a reproducible script receipt; every research thesis compiles into machine-monitored invalidation triggers; every resolved call updates an un-cheatable Brier Skill Score ledger that governs playbook evolution; and Tradoor supplies live order-flow, OI, liquidation, footprint, and Frost Script validation surfaces over HTTP/SSE/deep-links without leaking AGPL-3.0 copyleft into the core research engine.

---

## 2. Brief Orientation: Tradoor Shape & 2025–2026 Autonomous Research Paradigms

### 2.1 Tradoor (`tradoor-terminal/tradoor`) Architectural Shape & Integration Surfaces

*(Brief orientation only; full code/dependency audit is owned by `tradoor-analyst`.)*

Verified from `https://github.com/tradoor-terminal/tradoor` (metadata & `docs/architecture.md` inspected 2026-12-02: **449 stars, 89 forks, pushed 2026-12-02, License: `AGPL-3.0`**):

- **What Tradoor actually is:** A high-speed, self-hostable **browser trading & order-flow terminal** — **not** an AI/LLM framework and **not** a fundamental/on-chain research platform. Its core stack is a Rust workspace (`crates/core`, `codec`, `venues`, `store`, `ingest`, `render`, `wasm`, `frost-script`, `trade`, plus WASM footprint/heatmap crates), three Rust binaries (`tradoor-server` on Axum/Tokio, `tradoor-backfill`, `tradoor-recorder`), a SolidJS/Vite/Deno browser client (`web/`), WebGL2 on `OffscreenCanvas`, and PostgreSQL 18 (metadata only; candles live outside Postgres in immutable ~16-byte/min columnar partition files under `/data/{venue}/{SYMBOL}`).
- **Zero native AI/MCP layer:** Its only AI touchpoint is copying Pine Script v6 conversion prompts for external chat tools.
- **High-value integration surfaces for an autonomous researcher:**
  1. **Market Microstructure Read APIs (Server-side REST & SSE):**
     - `GET /api/catalog` (27 venues / ~18,200 markets, 24h stats) & `GET /api/history`
     - `GET /api/open-interest?coin=&step=&from=&venues=` (auto-starts recording any requested perp coin; 35d minute retention)
     - `GET /api/liquidations/{ticker}/live` (real-time cross-exchange SSE stream)
     - `GET /api/flow?coin=` & `/api/flow/minutes?market=` (minute-level net taker volume split cleanly across spot vs. perpetuals)
     - `GET /api/footprint?market&from&to` (packed price-level delta blobs for server-tracked BTC/ETH markets)
     - `GET /api/index/candles` (`TOTAL`, `TOTAL2`, `TOTAL3`, `TOTALES`, `OTHERS`, `BTC.D`, `ETH.D`, `USDT.D`, `VIX`)
     - `GET /api/signals` & offline `tradoor-server signal-research out.jsonl` (walk-forward 4h/1d/1w three-drive screener with historical replay)
     - Immutable columnar archives at `/data/{venue}/{SYMBOL}/manifest.json`
  2. **Execution, Visualization & Validation Surfaces:**
     - **Frost Script (`crates/frost-script`):** Pure WASM sandboxed indicator/strategy DSL (zero network/DOM access, bounded steps/memory) with multi-market reads (`cvd("bybit-perp")`, `close("okx-spot:ETH")`) and a strategy tester incorporating exchange fees, slippage, funding, 1m intrabar stop/target resolution, and Monte Carlo runs.
     - **Human Visual Bridge:** Deep-links (`?market=binance-perp:BTCUSDT&tf=4h`), programmable chart markup (`POST /api/drawings`), server-watched price alerts (`POST /api/alerts`), auto-settled trade journaling (`POST /api/journal`), and live-mark paper trading on Binance BTC/ETH/SOL perps (`/api/training/*`).
- **Critical architectural boundary:** Because Tradoor is **AGPL-3.0**, embedding or modifying Tradoor server crates inside a hosted commercial SaaS triggers network copyleft disclosure obligations. Conversely, running an unmodified self-hosted `tradoor-server` as a **decoupled sidecar** consumed over HTTP/SSE/deep-links (behind a thin adapter interface) gives our autonomous researcher institutional-grade multi-exchange microstructure data for free while keeping the research core license-clean, modular, and portable.

### 2.2 Five Load-Bearing Autonomous Research Paradigms (2025–2026)

Our five novel concepts build directly on five proven architectural breakthroughs from 2025–2026:

| Paradigm | Representative 2025–2026 Reference | Core Mechanism We Extract | What We Reject |
|---|---|---|---|
| **1. Un-cheatable Ratchet Loops** | Karpathy `autoresearch` (Mar 2026): immutable `prepare.py` + mutable `train.py` / `program.md` + git keep/revert | Hard separation between an **immutable evaluation harness** (cannot be touched by the agent) and **mutable Markdown research playbooks** improved only when out-of-sample metrics improve. | Blind parameter tweaking on noisy historical crypto price series (overfits immediately). |
| **2. Living Compounding Memory** | Karpathy `LLM Wiki` + `Graphiti`/`Zep` bi-temporal knowledge graphs | Replace stateless vector RAG with an **incremental, Git-versioned Markdown dossier + bi-temporal edges** (`valid_from`, `valid_to`, `ingested_at`) that tracks claim supersession and time-travel state. | Heavy batch GraphRAG re-indexing or operating a Neo4j cluster just to track 50 crypto protocols. |
| **3. Coding-Agent-as-Analyst** | `Dexter` ("Claude Code for finance"), `FinRobot` compute-vs-narration separation | Strict separation: **deterministic sandboxed Python/SQL/RPC scripts compute every number**; LLMs only plan queries, interpret verified outputs, and synthesize logic. | Letting LLMs do mental math, parse raw JSON balances by eye, or run unsandboxed shell commands on untrusted inputs. |
| **4. Evidence-Gated Adversarial Synthesis** | `TradingAgents`, `AlphaAgents`, `ARIS`, plus 2025–2026 *deliberation tax* findings | **Blind parallel Bull/Bear briefs over a frozen evidence bundle**, linted by a non-LLM citation gate before adjudication — avoiding sycophancy *and* multi-round debate drift. | Multi-turn free-form agent chatrooms that burn 10× tokens and converge to vague consensus. |
| **5. Properly Scored Forecasting & On-Chain Forensics** | ForecastBench / Resolved Market Forecasting (Brier/BSS), ERC-1967 proxy upgrade & timelock monitoring agents | Grade theses on **Brier Skill Score (BSS)** against market-implied odds (Polymarket / options / funding) and verify claims against live **bytecode/storage slots/treasury flows**. | Evaluating research agents on LLM-as-a-judge "report quality" or backtested Sharpe ratios polluted by lookahead bias. |

---

## 3. Deep Architectural Design: 5 Novel Autonomous Crypto Researcher Concepts

> Every concept below explicitly rejects the "LLM + RAG + chatbot + prose summary" anti-pattern. Each is specified with concrete schemas, deterministic vs. LLM boundaries, verification gates, evaluation metrics, failure defenses, and Tradoor integration hooks.

---

### Concept 1: Falsifiable Thesis & Calibration Engine ("The Epistemic Ratchet")

#### Core Thesis & Differentiating Moat
Almost every crypto analyst — human or AI — survives on **unfalsifiable optionality** ("bullish medium-term if macro cooperates, watch key support"). Because predictions are vague and never scored, the system never learns which research signals actually work in crypto regimes.

**The Epistemic Ratchet** enforces a ruthless rule: **the researcher is forbidden from publishing prose opinions.** Its sole first-class output is a **hash-locked `ThesisContract`** containing explicit, machine-resolvable probability forecasts, deterministic invalidation triggers, and an expiry horizon. Inspired by Karpathy's `prepare.py` vs. `program.md` boundary, an immutable **Resolution & Scoring Engine** grades every thesis against reality using proper scoring rules (Brier Score, Brier Skill Score vs. Polymarket/options/base-rate baselines, and Expected Calibration Error). Only empirically proven playbook revisions survive the Git ratchet.

#### Concrete Schema: `ThesisContract` & `ResolutionLedger`

```json
{
  "thesis_id": "TH-2026-12-0042",
  "commit_sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
  "created_at_utc": "2026-12-02T16:00:00Z",
  "asset": { "slug": "hyperliquid", "symbol": "HYPE", "market": "hyperliquid-perp:HYPEUSDC" },
  "playbook_version": "playbooks/perp-dex-fee-capture.md@git:a4c91f2",
  "regime_snapshot": { "btc_d": 58.4, "total3_7d_pct": 4.2, "asset_funding_8h_bps": 1.8 },
  "direction": "LONG_RELATIVE_BTC",
  "core_claim": "Protocol fee buybacks absorb >= 130% of net 30d unlock emissions while perp OI share rises.",
  "falsifiable_predictions": [
    {
      "pred_id": "P1",
      "question": "Will 30d cumulative protocol buyback USD exceed 30d net unlock USD by 2027-01-01?",
      "p_model": 0.72,
      "p_baseline": 0.50,
      "baseline_source": "historical_base_rate_perp_dex_v1",
      "resolve_at_utc": "2027-01-01T00:00:00Z",
      "oracle_expr": "dune:query_4819201.buyback_30d_usd > onchain:vesting_escrow_outflow('HYPE', 30d).net_usd"
    },
    {
      "pred_id": "P2",
      "question": "Will HYPE/BTC ratio close >= +15% above 2026-12-02 close before invalidation or 2027-01-15?",
      "p_model": 0.58,
      "p_baseline": 0.36,
      "baseline_source": "tradoor_historical_vol_lognormal_prior",
      "resolve_at_utc": "2027-01-15T00:00:00Z",
      "oracle_expr": "tradoor:ratio_close('hyperliquid-perp:HYPEUSDC/binance-perp:BTCUSDT') >= entry * 1.15"
    }
  ],
  "invalidation_triggers": [
    {
      "trigger_id": "INV1",
      "severity": "HARD_KILL",
      "expr": "tradoor:oi_share_7d_ma('HYPE') < 0.80 * entry_oi_share",
      "rationale": "Volume/OI flight breaks fee-capture flywheel."
    },
    {
      "trigger_id": "INV2",
      "severity": "HARD_KILL",
      "expr": "onchain:treasury_cex_outflow_7d_usd > 25000000",
      "rationale": "Unannounced foundation distribution invalidates supply-sink thesis."
    }
  ],
  "evidence_receipts": ["E-20261202-01", "E-20261202-02", "E-20261202-03"]
}
```

#### Core Execution Loop & Verification Gates
1. **Hypothesis Generation (LLM + Playbook):** Agent loads `playbooks/<sector>.md`, runs deterministic data fetchers, and drafts a `ThesisContract`.
2. **Gate 1 — Executability & Determinism Compiler (Non-LLM):** Parses every `oracle_expr` and `invalidation_triggers[].expr` into an AST and dry-runs each expression against live endpoints. If any predicate is ambiguous, non-deterministic, or unresolvable programmatically, the contract is **rejected**.
3. **Gate 2 — Immutable Hash Commit:** The compiled contract is written to an append-only `thesis_ledger` table with `commit_sha256` and timestamped externally (optional Git signed commit / OpenTimestamps). The agent has **zero `UPDATE`/`DELETE` SQL privileges** on committed predictions.
4. **Continuous Trigger Monitor (Pure Deterministic Cron/Worker):** Evaluates invalidation expressions on schedule (5m for price/OI/flow; 1h for on-chain/unlocks). Marks theses `INVALIDATED_EARLY` with exact breach timestamp and receipt.
5. **Automated Resolution & Post-Mortem (`prepare.py` Boundary):** At `resolve_at_utc`, an isolated evaluator script resolves `y ∈ {0, 1}` from canonical oracles and computes:
   - $\text{Brier} = \frac{1}{N}\sum_{i=1}^N (p_i - y_i)^2$
   - $\text{BSS} = 1 - \frac{\text{Brier}_{\text{model}}}{\text{Brier}_{\text{baseline}}}$ (positive = genuine predictive skill over naive/market priors)
   - $\text{ECE} = \sum_{b=1}^{B} \frac{|B_b|}{N} \left|\text{acc}(B_b) - \text{conf}(B_b)\right|$
6. **Playbook Ratchet (Offline Weekly/Monthly Loop):** After ≥ 25 newly resolved predictions (stratified by market regime to prevent bull-market luck), a Meta-Researcher inspects failure clusters (e.g., *"overconfident by +18% on governance fee-switch timelines"*) and opens a PR modifying `playbooks/*.md` or calibration temperature parameters. Edits are only merged if back-replayed on a **held-out** validation split of prior resolved episodes without degrading BSS.

#### Primary Evaluation Metrics
- **Rolling 90d Brier Skill Score (BSS)** vs. lognormal volatility prior (price) and Polymarket/base-rate prior (fundamental/governance events). Target: `BSS > +0.08`.
- **Expected Calibration Error (ECE)** across 10 probability bins. Target: `ECE < 0.05`.
- **Early-Invalidation Save Ratio:** Drawdown avoided by `HARD_KILL` triggers firing before full thesis expiry.
- **Null-Thesis Rate:** % of candidate ideas properly rejected as `NO_EDGE` (prevents forced over-trading).

#### Failure Modes & Defenses
- *Goalpost-moving / cherry-picking:* Defended by immutable append-only ledger + non-editable `prepare.py` evaluator + mandatory commit before observation.
- *Small-sample overfitting in crypto regimes:* Playbook ratchet strictly gated by minimum sample size ($n \ge 25$ independent theses, deduplicated by beta correlation so 10 correlated altcoin longs count as ~1.5 effective samples via Kish's effective sample size $N_{\text{eff}}$).
- *Goodharting on trivial predictions ("BTC > $1 tomorrow, p=0.99"):* Baseline BSS compares against market-implied/vol-adjusted prior (`p_baseline`), so trivial high-probability bets yield `BSS ≈ 0`.

#### Tradoor Interoperability
- Reads `tradoor-server` `/api/index/candles` (regime snapshot), `/api/open-interest`, and `/data` ratio candles (`venue:A/venue:B`) to resolve price/relative-strength predicates.
- Maps price invalidation triggers directly to `POST /api/alerts` and auto-logs paper validation trades via `/api/journal` or `/api/training` (for BTC/ETH/SOL).

---

### Concept 2: Forensic Truth-vs-Narrative Discrepancy Engine ("The Crypto Lie Detector")

#### Core Thesis & Differentiating Moat
Traditional equity markets have GAAP audits and SEC fraud penalties; crypto has anonymous multisigs, upgradeable proxies, wash-traded volume, stealth emissions, and founder threads claiming "decentralized fee capture" while a 2-of-3 EOA can drain the treasury. **The highest risk-adjusted edge in crypto is systematic falsification of consensus narratives** — finding both fatal red flags (short / rug-avoidance alpha) and *positive discrepancies* (protocols quietly shipping real revenue/code with zero CT hype).

Instead of summarizing what protocols say about themselves, **The Crypto Lie Detector** extracts atomic **Narrative Claims** from docs/governance/social channels and runs a **3-Layer Deterministic Forensic Diff** against (1) live smart-contract bytecode/storage/admin graphs, (2) on-chain treasury & fee SQL flows, and (3) Tradoor exchange microstructure.

#### Concrete Schema: `DiscrepancyRecord` & `EvidenceReceipt`

```json
{
  "discrepancy_id": "DISC-2026-12-0189",
  "protocol_slug": "example-lending-v3",
  "discrepancy_class": "STEALTH_CENTRALIZATION | PHANTOM_REVENUE | UNLOCK_MISREPRESENTATION | COMMIT_THEATER | WASH_FLOW | POSITIVE_STEALTH_TRACTION",
  "severity": "CRITICAL",
  "direction_implication": "BEARISH_STRUCTURAL",
  "narrative_claim": {
    "extracted_statement": "Protocol parameters and reserve treasury are immutable and governed exclusively by a 48h DAO timelock.",
    "source_url": "https://docs.example.xyz/security/governance",
    "captured_at_utc": "2026-12-01T10:12:00Z",
    "trust_level": "UNTRUSTED_NARRATIVE"
  },
  "ground_truth_finding": {
    "summary": "Core Vault proxy (0x8a...4f) ERC-1967 admin slot resolves to 2-of-3 Safe (0x3b...91) with 0s timelock; Guardian role can call upgradeToAndCall() bypassing Governor.",
    "quant_delta": { "claimed_timelock_sec": 172800, "actual_timelock_sec": 0, "tvl_at_risk_usd": 148200000 }
  },
  "evidence_receipts": [
    {
      "receipt_id": "E-RPC-99412",
      "verifier_script": "verifiers/evm_proxy_admin_audit.py",
      "script_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "chain": "arbitrum",
      "block_number": 284910221,
      "rpc_calls": [
        "eth_getStorageAt(0x8a...4f, 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103)",
        "eth_call(0x3b...91, getThreshold()) -> 2",
        "eth_call(0x3b...91, getOwners()) -> [0x11.., 0x22.., 0x33..]"
      ],
      "reproducible": true
    }
  ],
  "confidence_score": 0.99
}
```

#### Core Execution Loop & Verification Gates
1. **Claim Harvester (Quarantined LLM):** Ingests untrusted sources (whitepaper, docs, latest 20 governance proposals, founder announcements, top CT narratives). Runs with **zero tool/code execution privileges**; outputs strictly structured JSON `NarrativeClaim[]` categorized into 5 auditable domains: *Admin/Decentralization*, *Token Supply/Unlocks*, *Fee/Revenue/Burn*, *Shipping Velocity*, *Market Liquidity/Demand*.
2. **Audit Plan Compiler:** Maps each claim category to deterministic verifier modules:
   - *Control-Plane Auditor:* Checks ERC-1967 implementation/admin/beacon slots, Diamond facets, Solana upgrade authority, Safe multisig thresholds, timelock minDelay, and verified source diff vs. previous implementation via Etherscan/Sourcify/Blockscout.
   - *Economic/Treasury Auditor:* Runs parameterized SQL/RPC checks comparing claimed protocol revenue against actual fee-collector inflows minus token incentives (`net_protocol_profit`), plus labeled multisig outflows to CEX hot wallets and unlock-contract balances.
   - *Code-Velocity Auditor:* Parses GitHub commit DAGs — filters out merge commits, lockfile churn, README edits, and automated bot commits to measure true core-contract/node engineering velocity vs. marketing hype.
   - *Microstructure Auditor (Tradoor):* Compares "organic spot accumulation" claims against Tradoor `/api/flow` (spot vs. perp net taker flow divergence), `/api/open-interest` leverage build-up, and liquidation cascades.
3. **Gate 1 — Reproducible Sandbox Execution:** Every verifier runs inside an isolated container with read-only allowlisted API proxy access, emitting a content-addressed `EvidenceReceipt` pinned to `block_number` and `utc_timestamp`.
4. **Gate 2 — Independent Re-Verification (Zero-Receipt Drop Rule):** Before surfacing any `CRITICAL` or `HIGH` discrepancy, a deterministic validator re-executes the `verifier_script` hash against a secondary RPC/data source (e.g., Alchemy + public/Blockscout) to verify non-flakiness and zero decimal/proxy misreads. **Any discrepancy without a verified receipt is hard-dropped.**
5. **Discrepancy Scoring & Ranking:** Ranks findings by `materiality = log10(tvl_or_mcap_affected) * discrepancy_severity * narrative_consensus_strength`. (High consensus belief + verifiable contradiction = maximum alpha.)

#### Primary Evaluation Metrics
- **Verified Precision Rate:** % of surfaced `HIGH`/`CRITICAL` discrepancies independently confirmed true by human auditor / secondary chain query. Target: `>= 95%` (false positives kill user trust immediately).
- **Mean Time to Detect (MTTD):** Latency from on-chain proxy upgrade / stealth CEX treasury deposit / wash-flow divergence to verified receipt emission. Target: `< 15 min` for on-chain control plane, `< 24h` for economic/code audits.
- **Asymmetric Capture Rate:** Post-disclosure 7d/30d relative return (for `BEARISH_STRUCTURAL` short/avoid alerts and `POSITIVE_STEALTH_TRACTION` long alerts).

#### Failure Modes & Defenses
- *Malicious prompt injection inside Solidity comments, token names, or Discourse posts:* Strictly quarantined — Claim Harvester has zero code-execution tools; verifier scripts treat contract strings/metadata as opaque byte/UTF-8 data never concatenated into prompts for privileged executors.
- *Proxy & custom-slot blind spots (e.g., non-ERC-1967 proxies, Gnosis modules, Diamond EIP-2535):* Verifier library explicitly supports EIP-1967, EIP-1822, EIP-1967 Beacon, EIP-2535 `facets()`, and Safe `getModulesPaginated()`; unknown proxy patterns emit `UNVERIFIED_CUSTOM_PROXY` instead of claiming "immutable."
- *False-positive revenue accounting (internal contract shuffles counted as fees):* Parameterized protocol adapter schemas + cross-check against DefiLlama/Token Terminal baseline; flags accounting divergence rather than asserting fraud from a single transfer event.

#### Tradoor Interoperability
- Directly pairs on-chain/code discrepancies with Tradoor's **Order-Flow Truth** (`/api/flow` spot vs. perp CVD, `/api/open-interest`, `/api/liquidations`) to detect *"stealth insider distribution into perp-driven retail pumps"* — turning a static forensic report into a timed market signal with a one-click Tradoor chart deep-link.

---

### Concept 3: Continuous Event-Driven Living Research OS ("The Bi-Temporal Protocol Wiki")

#### Core Thesis & Differentiating Moat
Crypto fundamentals mutate hourly: a governance vote passes a fee switch, a $40M unlock cliff hits in 72 hours, a proxy upgrades, or perp OI doubles while spot CVD collapses. Stateless "deep research" prompts are obsolete the afternoon they are generated, while raw Telegram/X alert bots drown analysts in uncontextualized noise.

**The Living Research OS** fuses Karpathy's **LLM Wiki** (persistent, human-readable, compounding Markdown dossiers in Git) with **Bi-Temporal Knowledge Graph** semantics (`valid_from`, `valid_to`, `ingested_at`, inspired by Graphiti/Zep) and a **deterministic event bus**. The system maintains a living institutional memory of every tracked protocol, wakes the LLM *only* when an incoming event crosses deterministic materiality thresholds, patches the wiki atomically via Git commits, supersedes outdated facts without erasing history, and sends **delta-only intelligence** (*"What changed, which standing belief broke, and why it matters now"*).

#### Concrete Schema: Git Wiki + Bi-Temporal Claim Table

```text
research-vault/
├── playbooks/                    # Mutable research SOPs & materiality rules
├── protocols/
│   └── aave/
│       ├── dossier.md            # Human-readable living synthesis (auto-patched)
│       ├── contracts.yaml        # Canonical addresses, proxies, multisigs, timelocks
│       ├── tokenomics.yaml       # Supply, emissions, unlock schedule, fee plumbing
│       ├── theses/TH-001.md      # Active & historical theses linked to claims
│       └── receipts/             # Content-addressed JSON evidence receipts
└── ledger.duckdb                 # Bi-temporal claims, events, and delta logs
```

```sql
CREATE TABLE bitemporal_claims (
    claim_id        TEXT PRIMARY KEY,
    protocol_slug   TEXT NOT NULL,
    dimension       TEXT NOT NULL, -- 'governance' | 'tokenomics' | 'security' | 'revenue' | 'microstructure'
    subject_key     TEXT NOT NULL, -- e.g. 'fee_switch.status' or 'vault_v3.timelock_sec'
    claim_value     JSON NOT NULL, -- canonical typed value
    valid_from_utc  TIMESTAMP NOT NULL, -- when fact became true in the world
    valid_to_utc    TIMESTAMP,          -- NULL = currently valid; set on supersession
    ingested_at_utc TIMESTAMP NOT NULL, -- when the agent observed it (prevents lookahead)
    receipt_id      TEXT NOT NULL,
    superseded_by   TEXT
);

CREATE TABLE event_log (
    event_id        TEXT PRIMARY KEY,
    source          TEXT NOT NULL, -- 'onchain_proxy' | 'tally_gov' | 'unlock_clock' | 'github' | 'tradoor_regime'
    protocol_slug   TEXT NOT NULL,
    event_ts_utc    TIMESTAMP NOT NULL,
    materiality_z   DOUBLE NOT NULL, -- deterministic score [0..10]
    routed_to_llm   BOOLEAN NOT NULL,
    wiki_commit_sha TEXT
);
```

#### Core Execution Loop & Verification Gates
1. **Tier-0 Deterministic Watchers (Zero LLM Tokens):** Lightweight async workers monitor 6 event streams for tracked protocols:
   - On-chain control plane (new `Upgraded`, `AdminChanged`, `CallScheduled` timelock events, >0.5% float treasury moves).
   - Governance (new Snapshot/Tally proposals, quorum crossed, final 24h vote swings).
   - Unlock calendar clock (deterministic T-30d, T-7d, T-24h cliff reminders weighted by `% circulating supply` and `30d ADV`).
   - GitHub (tagged releases, security advisories, PR merges touching core contract directories).
   - Tradoor microstructure daemon (SSE `/api/liquidations`, 5m polling `/api/open-interest` & `/api/flow` for $>3\sigma$ OI/flow/basis regime shifts, `/api/signals` 4h/1d/1w turns).
   - Narrative anomaly watcher (curated source velocity spike).
2. **Gate 1 — Deterministic Materiality & Coalescing Router:** Every raw event is scored deterministically (`materiality_z`) and coalesced over a 15-minute window per protocol (preventing 50 liquidations during a market crash from triggering 50 LLM runs). Events below threshold (`materiality_z < 3.0`) are logged to `event_log` only — **zero LLM invocation**.
3. **Wiki Diff & Re-Evaluation (LLM Agent with Tool Sandbox):** For material events, the agent loads *only* the targeted protocol's `dossier.md` + active `bitemporal_claims` + affected `theses/*.md`, runs deterministic follow-up receipts if needed, and produces:
   - Bi-temporal SQL edge updates (closing `valid_to_utc` on superseded facts, inserting new receipt-backed claims).
   - A surgical Git patch to `dossier.md` (with `git diff` auditability).
   - A **Delta Brief** (strictly ≤ 120 words): *Event -> Supersedes Claim X -> Impact on Active Thesis -> Receipt -> Tradoor Deep-Link*.
4. **Gate 2 — Schema & Diff Integrity Linter (Non-LLM):** Rejects commits that delete historical receipts, overwrite `ingested_at_utc`, exceed delta verbosity limits, or introduce numbers absent from attached receipts.

#### Primary Evaluation Metrics
- **Signal-to-Noise Ratio (SNR) / Alert Fatigue Index:** Total daily alerts sent per 50 tracked protocols (Target: `< 5/day` normal regime, capped at `<= 12/day` in crash regimes via coalescing) AND human "useful/actionable" feedback rate (`> 70%`).
- **Context Freshness SLA:** Median lag between material on-chain/governance event and committed wiki patch (`< 10 min`).
- **LLM Cost Efficiency:** % of raw ingested events filtered out deterministically before hitting any LLM (`> 97%`).
- **Time-Travel Query Accuracy:** 100% deterministic reconstruction of *"what the system knew at timestamp T"* without future leakage.

#### Failure Modes & Defenses
- *Wiki drift / compounding hallucination ("telephone game" across 50 edits):* Mitigated by storing canonical facts in typed `bitemporal_claims` (each linked to an immutable `receipt_id`) and regenerating summary tables in `dossier.md` deterministically from SQL rather than letting the LLM rewrite prose over prose indefinitely.
- *Crash-day token explosion:* Per-hour and per-day hard token budget circuit breaker + 15-minute per-protocol event coalescing + macro-beta filter (suppresses idiosyncratic alerts when BTC moves >5% in 1h unless protocol-specific relative beta diverges >2σ).
- *Echo-chamber wiki:* Standalone Concept 3 can grow quietly bullish if fed friendly sources — which is why pairing it with Forensic Truth-Diffing (Concept 2) and Blind Adversarial Auditing (Concept 4) in Concept 5 is decisive.

#### Tradoor Interoperability
- Natural real-time pairing: Tradoor acts as the **Microstructure Event Producer** (`/api/open-interest`, `/api/liquidations/{ticker}/live`, `/api/flow`, `/api/signals`) AND the **Visual Alert Sink** (deep-linking every Delta Brief directly to `?market=...&tf=...` and updating chart annotations via `/api/drawings`).

---

### Concept 4: Adversarial Red/Blue/Quant Research Court ("The Evidence-Gated Tribunal")

#### Core Thesis & Differentiating Moat
When an analyst or fund is about to allocate meaningful size (e.g., entering a 2–12 week swing thesis or evaluating a newly launched L1/DeFi protocol), the single biggest failure mode of AI research is **confirmation bias disguised as fluency**. Yet 2025–2026 empirical benchmarks revealed that naive multi-agent debate rooms suffer a severe **"deliberation tax"**: agents mirror each other's framing, argue over unverified numbers, burn 10× tokens across 4–6 rounds, and perform *worse* than calibrated single-pass pipelines.

**The Evidence-Gated Tribunal** fixes adversarial multi-agent research through three strict architectural invariants:
1. **Frozen Shared Evidence First:** A non-partisan Coding Collector generates a numbered, reproducible `EvidenceBundle (E1..En)` *before* any directional advocate exists.
2. **Structural Information Isolation (Blind Single-Round Briefs):** Four specialized benches — **Blue (Catalyst/Long)**, **Red (Forensic Short-Seller)**, **Contract/Tokenomics Auditor**, and **Quant Simulator** — work in parallel with **zero visibility into each other's prose**, preventing sycophantic convergence.
3. **Non-LLM Citation Compiler Before the Judge:** Every factual claim or number lacking a valid `[E#]` binding (or contradicting the receipt's numerical value) is **stripped/penalized deterministically before adjudication**. The Judge never forces fake unanimity; it emits a **Crux Matrix** pinpointing the 1–3 unresolved empirical variables that separate Bull from Bear.

#### Concrete Schema: `CourtPacket` & `CruxVerdict`

```json
{
  "case_id": "COURT-2026-12-0017",
  "protocol_slug": "pendle",
  "evidence_bundle_sha256": "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
  "artifacts_count": 19,
  "linter_audit": {
    "blue_claims_submitted": 14, "blue_claims_admitted": 13, "blue_rejected_uncited": 1,
    "red_claims_submitted": 16,  "red_claims_admitted": 16,  "red_rejected_uncited": 0,
    "quant_sim_exit_code": 0,    "auditor_critical_flags": 0
  },
  "verdict": {
    "verdict_class": "ASYMMETRIC_LONG_CONDITIONAL | STRUCTURAL_AVOID | CROWDED_SHORT | NO_EDGE_PASS",
    "consensus_verified_facts": [
      "Protocol fee revenue annualized at $42.1M [E04]; 80% routed to vePENDLE holders [E07].",
      "Admin multisig is 4-of-6 Safe behind 48h timelock [E11]."
    ],
    "unresolved_cruxes": [
      {
        "crux_id": "CRUX-1",
        "variable": "Post-points-campaign TVL stickiness across top 3 restaking pools",
        "blue_assumption": ">= 65% retention based on rollover rate of Q3 maturities [E14]",
        "red_assumption": "<= 35% retention because 71% of TVL sits in top 12 yield-farming wallets [E15]",
        "decisive_observable": "7-day net TVL retention after Dec 26 maturity rollover",
        "sensitivity_to_fair_value_pct": 48.0
      }
    ],
    "quant_scenarios": {
      "bear_ev_pct": -34.0, "base_ev_pct": 22.0, "bull_ev_pct": 68.0,
      "p_bear": 0.30, "p_base": 0.45, "p_bull": 0.25, "expected_value_pct": 16.7
    },
    "recommended_action": "WAIT_FOR_CRUX_1_RESOLUTION_OR_HALF_SIZE"
  }
}
```

#### Core Execution Loop & Verification Gates
1. **Stage 0 — Evidence Freeze (Deterministic Coding Collector):** Runs standard + protocol-specific Python/SQL/RPC/Tradoor collectors to generate `EvidenceBundle` (`E01..En`, each containing exact query, block height, raw value, and formatted summary).
2. **Stage 1 — Blind Parallel Benches (1-Pass, No Cross-Talk):**
   - **Blue Bench (Long Advocate):** Given `EvidenceBundle` only. Must argue the strongest falsifiable bull case and propose up to 3 additional read-only collector queries if missing upside evidence.
   - **Red Bench (Forensic Short-Seller):** Given `EvidenceBundle` only. Paid (via system objective) exclusively to dismantle valuation, tokenomics, centralization, competitive moat, and crowded-positioning narratives.
   - **Contract & Tokenomics Auditor:** Mechanically maps upgradeability, admin keys, unlock cliffs, and fee-accrual contract routing. Directional opinion explicitly banned.
   - **Quant Simulator:** Writes and runs a sandboxed Python notebook (unlock absorption math, dilution-adjusted FDV multiples, Monte Carlo drawdown scenarios, and optionally a Frost Script / historical Tradoor partition backtest of the market-structure thesis). Outputs deterministic JSON tables + charts.
3. **Stage 2 — Optional Targeted Discovery (Max 1 Round):** Any missing evidence requested by Red/Blue is executed deterministically and appended as `E(n+1)..Em` (shared with *both* sides). Hard cap: **1 discovery round** to kill the deliberation tax.
4. **Gate 1 — Non-LLM Citation & Consistency Compiler:** Parses structured briefs (`claim`, `cited_ids[]`, `numeric_assertions[]`). Drops every claim without valid `[E#]`, flags any number deviating >1% from its cited receipt, and injects a penalty score visible to the Judge.
5. **Stage 3 — Cross-Model Evidence-Gated Judge:** Ideally runs on a **distinct model family** from the advocates (reducing correlated model bias). Receives only admitted claims + Auditor report + Quant Simulator output + linter rejection stats. Outputs a **Crux Verdict** (never forced consensus).

#### Primary Evaluation Metrics
- **Citation Admission Rate:** % of advocate claims passing the deterministic Citation Compiler (`> 92%` target; monitors prompt/evidence quality).
- **Crux Decisiveness Score:** Post-hoc check of whether the Judge's top 1–3 identified cruxes actually explained >60% of the subsequent 30d–90d price/fundamental variance.
- **Bear-Override Value:** Drawdowns avoided when Red Bench + Auditor force a `STRUCTURAL_AVOID` or `NO_EDGE_PASS` on assets with high CT hype.
- **Cost & Latency per Case:** Strict ceiling of `< $1.50` per full case and `< 3 minutes` wall-clock (enforced by 1-round cap and parallel benches).

#### Failure Modes & Defenses
- *Deliberation tax / runaway debate loops:* Hard-capped at **1 blind parallel pass + max 1 shared evidence supplement + 1 Judge pass**. No agent-to-agent conversational ping-pong.
- *Same-model correlated blind spots:* Cross-model routing option (e.g., Frontier Model A for Red/Blue, Frontier Model B for Judge) + deterministic Quant/Auditor benches whose outputs are code, not LLM opinions.
- *Both benches arguing over irrelevant trivia:* Judge is required to rank cruxes by Quant Simulator **valuation sensitivity (`sensitivity_to_fair_value_pct`)**, automatically pruning low-impact nitpicks.

#### Tradoor Interoperability
- Stage 0 Collector pulls Tradoor historical partitions, OI/flow/liquidation stats, and macro index context (`BTC.D`, `TOTAL3`) into `EvidenceBundle`.
- Quant Simulator can compile technical/order-flow hypotheses into **Frost Script** strategies for realistic fee/slippage/funding/Monte Carlo verification inside Tradoor's engine.

---

### Concept 5: Composable Hybrid Synthesis — **Crux** ("Living Forensic Wiki + Receipt-Gated Crux Audit + Brier Ratchet")

#### Core Thesis & Differentiating Moat
Why do Concepts 1–4 each have an Achilles' heel when built in isolation?
- **Concept 1 alone** (Brier Engine) calibrates well, *but* lacks deep forensic truth-diffing and real-time event reactivity.
- **Concept 2 alone** (Forensic Lie Detector) catches devastating discrepancies, *but* produces point-in-time reports that decay quickly and don't self-calibrate over time.
- **Concept 3 alone** (Living Wiki OS) keeps crisp compounding memory and low-noise alerts, *but* can silently drift into a polished bullish echo chamber without adversarial stress-testing and forensic checks.
- **Concept 4 alone** (Adversarial Court) produces institutional-grade IC verdicts, *but* is too expensive to run continuously, stateless across time, and uncalibrated without a resolution ledger.

**Crux** does **NOT** naively bolt four bloated engines together. Instead, it discovers the **minimal composable spine** shared by all four — **four lightweight layers over one unified storage substrate (Git + SQLite/DuckDB + Python Sandbox)**:

1. **One Truth Substrate (from Concept 2 + 3):** Every fact entering the system is a **content-addressed `EvidenceReceipt`** produced by deterministic code (on-chain RPC/proxy diff, SQL fees/treasury, GitHub velocity, Tradoor microstructure). Claims live in a **Git-backed Protocol Wiki + Bi-Temporal SQLite/DuckDB ledger** — zero vector DB, zero Neo4j cluster, zero redundant ETL.
2. **Two-Speed Compute Architecture (solving the cost & latency trade-off):**
   - **Fast/Cheap Loop (98% of runtime — $0 LLM cost):** Deterministic Event Watchers (on-chain, governance, unlocks, Tradoor OI/flow/liquidations/signals) check standing invalidation triggers and materiality thresholds. Only material deltas wake a lightweight **Wiki Patcher** (single LLM call) to update the bi-temporal dossier and push a 5-line Delta Brief.
   - **Deep/Adversarial Loop (2% of runtime — triggered on new thesis creation, critical forensic discrepancy, or major regime break):** Invokes a **lean Blind Red/Blue Crux Audit** (Forensic-Bear + Catalyst-Blue + Deterministic Quant/Contract Receipt Bundle -> Non-LLM Citation Linter -> Evidence-Gated Judge) to emit a **Hash-Locked `ThesisContract`**.
3. **One Compounding Moat (from Concept 1):** Every `ThesisContract` commits falsifiable predictions + machine-checkable invalidation triggers to the immutable Resolution Ledger. Weekly automated post-mortems score **Brier Skill Score (BSS)** and **Calibration (ECE)** — and run a Karpathy-style **Git Ratchet** over versioned Markdown playbooks (`playbooks/*.md`) and materiality rules (with human PR sign-off in MVP/V1).
4. **Decoupled Tradoor Sidecar:** Tradoor provides real-time multi-exchange order-flow, OI, liquidation SSE, macro indices, historical partitions, deep-links, alerts, and Frost Script/journal validation over clean HTTP/SSE/CLI adapters — completely optional and AGPL-isolated.

#### Concrete Unified Primitives
Crux uses only **4 core data objects** across the entire system (preventing over-engineering):
1. `EvidenceReceipt` (immutable JSON + `script_sha256` + `block_height` + `observed_at_utc`)
2. `BiTemporalClaim` (typed SQL row linking `protocol_slug` + `subject_key` -> `receipt_id` with `valid_from/valid_to/ingested_at`)
3. `DiscrepancyRecord` (structured diff between `UNTRUSTED_NARRATIVE` claim and verified `EvidenceReceipt`)
4. `ThesisContract` (hash-locked Crux Verdict with falsifiable `oracle_expr` predictions, `HARD_KILL` triggers, and Brier resolution state)

#### Primary Evaluation Metrics (End-to-End System Scorecard)
- **Epistemic Edge:** Rolling 90d **Brier Skill Score (`BSS > +0.08`)** and **Calibration (`ECE < 0.05`)** across resolved theses.
- **Forensic Precision:** `>= 95%` verified accuracy on `HIGH`/`CRITICAL` truth-vs-narrative discrepancies; `0%` uncited numeric claims passing the Citation Linter.
- **Operational Economics:** `> 97%` of raw events filtered deterministically (`$0` LLM); total operating cost `$30–$180/mo` for 50 actively tracked protocols.
- **Signal Utility:** `< 5` Delta Briefs/day in normal markets, `> 70%` analyst actionability rating, and measurable drawdown saved by early `HARD_KILL` triggers.

#### Failure Modes & Defenses
- *Risk of over-engineering / scope creep:* Explicitly neutralized by the **4-object data model** (Git + DuckDB/SQLite + Python sandbox; no LangGraph spaghetti, no Neo4j, no Kubernetes, no vector store) and strict MVP phasing (see Section 5.6).
- *All security & epistemic defenses inherited cleanly:* Untrusted narrative quarantine, read-only allowlisted sandbox proxy, non-LLM Citation Linter, immutable resolution ledger, event coalescing + daily token circuit breaker, and strict research-only (non-execution, non-advisory) posture.

---

## 4. Rigorous Comparative Scoring Matrix

### Scoring Rubric (1 = Weak / High Friction, 5 = Best-in-Class)

- **Novelty & Moat (Weight 20%):** Structural differentiation vs. Kaito, Messari AI, Nansen AI, AIXBT, Perplexity Finance, and generic OSS wrappers; compounding defensibility over time.
- **Actual Decision / Alpha Utility (Weight 25%):** Direct usefulness for generating asymmetric longs/shorts, avoiding blowups, and sizing/timing real crypto decisions.
- **Anti-Hallucination Rigor (Weight 20%):** Resistance to fabricated numbers, sycophancy, prompt injection, stale metrics, and lookahead bias.
- **MVP Feasibility — 1–2 Engineers (Weight 15%):** Ability to ship a real, trustworthy, end-to-end MVP in 2–4 weeks without infrastructure sprawl.
- **Operating Cost Efficiency (Weight 10%):** Steady-state monthly LLM + data API + infra spend for monitoring 30–50 crypto assets (5 = very cheap `< $100/mo`, 1 = very expensive `> $1,000/mo`).
- **Tradoor Composability (Weight 10%):** Natural architectural synergy with Tradoor's microstructure APIs, partitions, Frost Script, alerts, journal, and deep-links without AGPL entanglement.

### Side-by-Side Concept Evaluation

| Criterion (Weight) | C1: Falsifiable Thesis & Calibration | C2: Forensic Truth-vs-Narrative | C3: Event-Driven Living Wiki OS | C4: Adversarial Red/Blue/Quant Court | **C5: Crux (Composable Synthesis)** |
|---|---:|---:|---:|---:|---:|
| **Novelty & Moat (20%)** | 4.5 | 4.5 | 4.0 | 3.5 | **5.0** |
| **Decision / Alpha Utility (25%)** | 4.0 | 4.5 | 4.0 | 4.0 | **5.0** |
| **Anti-Hallucination Rigor (20%)** | 4.0 | 5.0 | 3.5 | 4.5 | **5.0** |
| **MVP Feasibility, 1–2 Eng (15%)** | 4.5 | 4.0 | 4.0 | 3.5 | **4.0** |
| **Operating Cost Efficiency (10%)** | 4.5 | 4.0 | 4.5 | 2.5 | **4.0** |
| **Tradoor Composability (10%)** | 4.0 | 3.5 | 5.0 | 3.5 | **5.0** |
| **Unweighted Mean (/5.0)** | 4.25 | 4.25 | 4.17 | 3.58 | **4.67** |
| **Weighted Score (/5.0)** | **4.23** | **4.38** | **4.08** | **3.78** | **4.75** |

### Candid Score Justification & When to Pick a Standalone Alternative

- **Why C4 (Standalone Adversarial Court) scores lowest (3.78):** Adversarial debate alone is already partially explored in open source (`TradingAgents`, `FinRobot`), suffers the highest token cost per query (2.5/5), and stays stateless without a Living Wiki or Resolution Ledger. Its *best* mechanism — blind Red/Blue briefs gated by a deterministic Citation Linter — belongs as an **on-demand module** inside C5, not a standalone always-on product.
- **Why C3 (Standalone Living Wiki OS) scores 4.08:** Superb UX, cost control, and Tradoor synergy (5.0), *but* a wiki without forensic verification or adversarial pushback risks becoming a fast, well-organized summary of consensus narratives (3.5 anti-hallucination rigor).
- **Why C1 (Standalone Calibration Engine) scores 4.23:** Deeply novel moat (almost nobody in crypto scores AI theses on Brier Skill Score!), high MVP feasibility, and cheap — *but* calibration is a *feedback loop*, not an edge source by itself. Without forensic truth-diffing (C2) feeding asymmetric insights into the contracts, you just calibrate mediocre consensus forecasts.
- **Why C2 (Standalone Forensic Lie Detector) is the strong runner-up (4.38):** Highest immediate anti-hallucination rigor (5.0) and sharpest standalone alpha (especially for risk avoidance, shorting vaporware, and spotting stealth traction). **Pick pure C2** *only if* the user specifically wants a focused **crypto forensic audit / short-report generator** rather than a continuously operating autonomous research desk.
- **Why C5 (Crux) wins decisively (4.75):** It achieves 5.0 on the three highest-value dimensions (*Novelty & Moat*, *Decision/Alpha Utility*, *Anti-Hallucination Rigor*) while sacrificing only 0.5 points on MVP feasibility vs. C1 — a gap fully closed by staging the build vertically (Section 5.6) so Weeks 1–4 ship a razor-sharp working core without over-engineering.

---

## 5. Strawman #1 Recommendation: **Crux** — Full System Architecture

### 5.1 Why **Crux** Wins Over All Four Standalone Designs

1. **Closing the Three Fatal Gaps Simultaneously:**
   - *Gap A (Truth vs. Hype):* Solved by mandatory deterministic **Evidence Receipts** and **Forensic Truth-vs-Narrative Diffs** (from C2).
   - *Gap B (Static Reports vs. 24/7 Markets):* Solved by the **Bi-Temporal Living Wiki** + deterministic **Event Materiality Daemon** (from C3).
   - *Gap C (Sycophancy & Unaccountable Calls):* Solved by **Blind Red/Blue Crux Auditing** (from C4, invoked *only* on material triggers to eliminate the deliberation tax) feeding a **Hash-Locked Brier Calibration Ratchet** (from C1).
2. **Compounding Institutional Moat:** Every week Crux operates, two proprietary assets compound that no prompt-wrapper competitor can copy:
   - A **verified bi-temporal dataset of protocol realities vs. narratives** (every historical proxy change, unlock absorption outcome, and fee-switch reality pinned to exact blocks).
   - A **calibrated empirical track record + battle-tested Markdown playbooks** refined by real resolved Brier scores across crypto market regimes.
3. **Disciplined Engineering Simplicity:** Zero heavyweight distributed infrastructure. The entire V0/V1 runs cleanly on a **single VPS or developer workstation** using **Git + SQLite/DuckDB + Python + isolated container sandbox + optional self-hosted `tradoor-server` sidecar**.

---

### 5.2 End-to-End System Architecture

#### High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph Sources["External Data Plane (Read-Only)"]
        S1["On-Chain RPC / Etherscan / Sourcify / Safe"]
        S2["SQL & Fundamentals (Dune / DefiLlama / Tokenomist)"]
        S3["Code & Governance (GitHub / Tally / Snapshot / Discourse)"]
        S4["Untrusted Narratives (Docs / Whitepapers / CT / News)"]
        S5["Tradoor Sidecar (REST / SSE / Partitions / Frost Script)"]
    end

    subgraph Gate0["Tier-0 Deterministic Watchers & Quarantine ($0 LLM)"]
        W1["Event Bus & Materiality Router (15m Coalescer + Token Cap)"]
        Q1["Untrusted Narrative Quarantine (Zero-Tool Claim Extractor)"]
        C1["Sandboxed Coding Collector (Allowlisted Read-Only Proxy)"]
    end

    subgraph Store["Unified Local State Plane"]
        DB["SQLite / DuckDB (Bi-Temporal Claims, Events, Brier Ledger)"]
        GIT["Git Protocol Wiki (dossier.md, contracts.yaml, receipts/, playbooks/)"]
    end

    subgraph FastPath["Fast Loop (Delta Updates)"]
        WP["Surgical Wiki Patcher (Single LLM Pass)"]
        DL["Delta Brief Emitter (<=120w + Tradoor Deep-Link)"]
    end

    subgraph DeepPath["Deep Loop (Material Triggers / New Theses Only)"]
        BL["Blue Bench (Catalyst Advocate - Blind)"]
        RD["Red Bench (Forensic Short-Seller - Blind)"]
        AU["Deterministic Auditor & Quant Simulator (Python / Frost Script)"]
        CL["Non-LLM Citation & Number Linter (Hard Drop Uncited)"]
        JG["Evidence-Gated Judge (Cross-Model Crux Verdict)"]
    end

    subgraph Ratchet["Immutable Epistemic Ratchet (prepare.py Boundary)"]
        TC["Hash-Locked ThesisContract (Invalidation Triggers + p_model)"]
        EV["Deterministic Oracle Resolver (Brier / BSS / ECE)"]
        PM["Weekly Meta-Postmortem -> Playbook PR (Human Approval)"]
    end

    S1 & S2 & S3 & S5 --> W1
    S1 & S2 & S3 & S5 --> C1
    S4 --> Q1
    C1 -->|"Content-Addressed EvidenceReceipt (E#)"| GIT
    C1 --> DB
    Q1 -->|"UNTRUSTED_NARRATIVE JSON"| DeepPath

    W1 -->|"materiality_z >= 3.0"| WP
    W1 -->|"Trigger Breach / Major Regime Shift"| DeepPath
    W1 -->|"Check HARD_KILL Predicates"| EV

    WP --> GIT
    WP --> DB
    WP --> DL

    DB & GIT --> BL & RD & AU
    BL & RD & AU --> CL
    CL -->|"Admitted Receipt-Backed Claims Only"| JG
    JG --> TC
    TC -->|"Append-Only Signed Commit"| DB
    TC -->|"Push Alerts & Journal Entries"| S5
    EV -->|"Resolved Outcomes"| PM
    PM -->|"Ratchet PR if Held-Out BSS Improves"| GIT
```

#### Deep Audit & Verification Sequence (Eliminating the Deliberation Tax)

```mermaid
sequenceDiagram
    participant Trig as Materiality Router
    participant Coll as Sandboxed Collector
    participant Quar as Narrative Quarantine
    participant Bench as Blind Benches (Blue / Red / Quant)
    participant Lint as Non-LLM Citation Linter
    participant Judge as Evidence-Gated Judge
    participant Ledg as Immutable Brier Ledger
    participant Trad as Tradoor Sidecar

    Trig->>Coll: Trigger Case (Protocol + Playbook)
    Coll->>Trad: Fetch OI, Flow, Liquidations, Partitions
    Coll-->>Coll: Execute RPC/SQL/GitHub verifiers -> Freeze E01..En
    Trig->>Quar: Extract NarrativeClaim[] (Zero-Tool LLM)
    par Blind Parallel Execution (No Cross-Visibility)
        Coll->>Bench: Frozen EvidenceBundle + NarrativeClaim[]
        Bench-->>Bench: Blue (Bull), Red (Forensic Bear), Quant (Python/Frost)
    end
    Bench->>Lint: Submit Typed Claims + Numeric Assertions
    Lint-->>Lint: Verify [E#] exists & numbers match <=1% tolerance
    Note over Lint: Uncited or mismatched claims HARD-DROPPED
    Lint->>Judge: Admitted Claims + Rejection Scorecard
    Judge->>Ledg: Emit Crux ThesisContract (SHA-256 locked)
    Ledg->>Trad: Register Invalidation Alerts & Chart Deep-Link
```

---

### 5.3 State & Memory Model

Crux uses **zero external cloud databases** for MVP/V1: **Git** handles human-readable dossiers, versioned playbooks, and audit diffs; **SQLite (or DuckDB)** handles bi-temporal structured claims, receipts, event deduplication, and the immutable resolution ledger.

#### Repository Layout (`crux-vault/`)

```text
crux-vault/
├── playbooks/                        # Mutable Markdown SOPs (Karpathy program.md pattern)
│   ├── core-research-rules.md
│   ├── sector-perp-dex.md
│   ├── sector-lending-cdp.md
│   └── forensic-checklist.md
├── verifiers/                        # Deterministic versioned Python/SQL/Frost scripts
│   ├── evm_proxy_admin_audit.py
│   ├── treasury_cex_flow.py
│   ├── github_substantive_velocity.py
│   └── tradoor_microstructure_diff.py
├── protocols/
│   └── <slug>/
│       ├── dossier.md                # Living summary (auto-regenerated tables + patched narrative)
│       ├── registry.yaml             # Verified contracts, Safe addresses, GitHub repos, Tradoor symbols
│       ├── discrepancies.jsonl       # Verified truth-vs-narrative discrepancies
│       ├── theses/TH-XXXX.json       # Hash-locked ThesisContracts
│       └── receipts/E-XXXX.json      # Content-addressed immutable EvidenceReceipts
└── state/
    └── crux.db                       # SQLite WAL / DuckDB ledger
```

#### Core Relational Schema (`state/crux.db`)

```sql
-- 1. Content-addressed Evidence Receipts (Immutable)
CREATE TABLE evidence_receipts (
    receipt_id       TEXT PRIMARY KEY,          -- 'E-' || sha256(script_sha256 || params || raw_output)[:12]
    protocol_slug    TEXT NOT NULL,
    verifier_name    TEXT NOT NULL,
    script_sha256    TEXT NOT NULL,
    params_json      TEXT NOT NULL,
    chain_or_venue   TEXT NOT NULL,
    block_or_bar_ts  TEXT NOT NULL,             -- exact block height or closed bar UTC
    observed_at_utc  TEXT NOT NULL,
    extracted_json   TEXT NOT NULL,             -- typed numbers/booleans used by Citation Linter
    raw_artifact_uri TEXT NOT NULL
);

-- 2. Bi-Temporal Protocol Facts (Supersession without history loss)
CREATE TABLE bitemporal_claims (
    claim_id         TEXT PRIMARY KEY,
    protocol_slug    TEXT NOT NULL,
    subject_key      TEXT NOT NULL,
    value_json       TEXT NOT NULL,
    valid_from_utc   TEXT NOT NULL,
    valid_to_utc     TEXT,                      -- NULL while active
    ingested_at_utc  TEXT NOT NULL,
    receipt_id       TEXT NOT NULL REFERENCES evidence_receipts(receipt_id),
    superseded_by    TEXT
);
CREATE INDEX idx_claims_active ON bitemporal_claims(protocol_slug, subject_key) WHERE valid_to_utc IS NULL;

-- 3. Immutable Falsifiable Thesis & Prediction Ledger (Append-only for agent role)
CREATE TABLE thesis_contracts (
    thesis_id        TEXT PRIMARY KEY,
    protocol_slug    TEXT NOT NULL,
    playbook_git_sha TEXT NOT NULL,
    contract_json    TEXT NOT NULL,
    commit_sha256    TEXT NOT NULL,             -- SHA-256 of canonical contract_json
    status           TEXT NOT NULL CHECK (status IN ('ACTIVE','INVALIDATED_EARLY','RESOLVED','EXPIRED_UNRESOLVED')),
    created_at_utc   TEXT NOT NULL,
    closed_at_utc    TEXT
);

CREATE TABLE predictions (
    pred_id          TEXT PRIMARY KEY,
    thesis_id        TEXT NOT NULL REFERENCES thesis_contracts(thesis_id),
    p_model          REAL NOT NULL CHECK (p_model >= 0.01 AND p_model <= 0.99),
    p_baseline       REAL NOT NULL CHECK (p_baseline >= 0.01 AND p_baseline <= 0.99),
    oracle_expr      TEXT NOT NULL,
    resolve_at_utc   TEXT NOT NULL,
    resolved_outcome INTEGER CHECK (resolved_outcome IN (0, 1)),
    brier_model      REAL,
    brier_baseline   REAL,
    resolved_receipt TEXT REFERENCES evidence_receipts(receipt_id)
);

-- 4. Event Coalescing & Token Budget Guardrail
CREATE TABLE budget_ledger (
    day_utc          TEXT PRIMARY KEY,
    llm_tokens_used  INTEGER NOT NULL DEFAULT 0,
    llm_cost_usd     REAL NOT NULL DEFAULT 0.0,
    cases_run        INTEGER NOT NULL DEFAULT 0,
    delta_runs       INTEGER NOT NULL DEFAULT 0,
    hard_cap_usd     REAL NOT NULL DEFAULT 10.0
);
```

---

### 5.4 Verification Gates & Adversarial Security Boundaries

To survive adversarial crypto environments (and avoid becoming glorified AI slop), Crux enforces **five non-negotiable deterministic gates**:

| Gate | Layer | Enforcement Mechanism (100% Non-LLM) | Threat Neutralized |
|---|---|---|---|
| **Gate A: Narrative Quarantine** | Ingestion | Untrusted text (ERC-20 names/symbols, Discourse posts, CT threads, Solidity comments, GitHub READMEs) is processed exclusively by a **zero-tool extraction step** emitting strict JSON schema (`NarrativeClaim[]`), wrapped in data-only delimiters. Never allowed to emit SQL, Python, shell commands, or URLs. | Indirect prompt injection via poisoned governance posts, malicious token metadata, or trojanized READMEs. |
| **Gate B: Read-Only Egress-Allowlisted Sandbox & Tool Pinning** | Execution | Coding Collector & Quant Simulator execute inside an ephemeral sandbox (Docker/gVisor with `--network=internal`) talking ONLY to an allowlisted **Read-Only Data Proxy** (RPC, Dune, DefiLlama, GitHub read-only, localhost Tradoor). External MCP tool schemas are **SHA-256 hash-pinned** in a local lockfile (blocking silent tool-description rug-pulls). Zero wallet private keys, zero write endpoints, zero arbitrary HTTP egress. | SSRF, sandbox escape, MCP tool-poisoning/rug-pulls, unauthorized fund movement, accidental live order placement. |
| **Gate C: Receipt Reproducibility & Unit Safety** | Truth Layer | Every verifier enforces dynamic `decimals()` lookup from chain state, explicit ERC-1967/Beacon/Diamond/Safe checks, and stamps `block_or_bar_ts` + `observed_at_utc`. Critical discrepancies require secondary-source replay confirmation before alerting. | Silent decimal errors (6 vs 8 vs 18), proxy misreads, stale cache lies, lookahead leakage. |
| **Gate D: Citation & Numerical Consistency Linter** | Synthesis | Deterministic parser inspects every Blue/Red/Judge claim: (1) must cite valid `receipt_id` in current `EvidenceBundle`; (2) every numeric literal extracted from claim must match cited `extracted_json` within ≤1% rounding tolerance or trace to a verified Quant Simulator stdout variable. Uncited claims are **hard-dropped**. | LLM arithmetic hallucinations, invented TVL/revenue numbers, rhetorical bluffing. |
| **Gate E: Immutable Commit + Budget Circuit Breaker** | Ops & Eval | `thesis_contracts` and `predictions` enforce SQLite triggers blocking `UPDATE`/`DELETE` on `p_model`, `oracle_expr`, and `commit_sha256`. `budget_ledger` hard-caps daily LLM spend and coalesces crash-day alert storms into 15-minute macro-adjusted batches. | Retrospective cheating/goalpost-moving, runaway daemon token burn, alert fatigue. |

---

### 5.5 Autonomous vs. Human-in-the-Loop Cadence

Crux explicitly avoids both extremes (passive chatbot requiring constant prompting *and* reckless unattended trading bot):

| Cadence | Mode | Exact Activity | LLM Cost |
|---|---|---|---|
| **Continuous (1m–5m)** | **100% Autonomous (Deterministic)** | Poll/stream Tradoor OI, liquidations, net taker flow, price invalidation triggers; watch on-chain proxy/timelock/Safe events and unlock clocks. | **$0** |
| **Event-Driven (15m coalesced)** | **Autonomous (Budget-Capped)** | When `materiality_z >= 3.0`, run Sandboxed Collector -> Surgical Wiki Patch (Git commit) -> push ≤120-word **Delta Brief** to Telegram/CLI with Receipt ID + Tradoor deep-link. | ~$0.03–$0.10 / delta |
| **On-Demand or High-Impact Trigger** | **Autonomous Audit -> Human Decision** | Run full **Blind Red/Blue/Quant Crux Court** (on new protocol onboarding, `CRITICAL` forensic discrepancy, or major regime shift) -> commit `ThesisContract` + push Crux Brief + register Tradoor alerts. **Human decides any real capital allocation.** | ~$0.40–$1.20 / case |
| **Daily (00:05 UTC)** | **100% Autonomous (Deterministic)** | Run `oracle_resolver.py` against all predictions reaching `resolve_at_utc` or `HARD_KILL` breach; update Brier/BSS/ECE dashboard. | **$0** |
| **Weekly (Sunday)** | **Autonomous Draft -> Human PR Merge** | Meta-Researcher generates weekly Calibration Report + proposed diffs to `playbooks/*.md` & materiality weights. **Human reviews and merges PR** (preventing silent playbook drift). | ~$0.50–$1.50 / week |

---

### 5.6 Concrete Phased Roadmap: MVP -> V1 -> V2 (1–2 Engineers)

#### Phase 1 — MVP (Weeks 1–4): "The Verified Forensic Dossier & Thesis Ledger"
*Goal: Prove zero-hallucination forensic value and end-to-end thesis tracking on 10–15 target protocols with zero bloat.*

- **Build:**
  1. **Unified Core (`crux-core`, Python 3.12 + SQLite WAL + Git):** `crux-vault/` layout, immutable `evidence_receipts`, `bitemporal_claims`, and `thesis_contracts` schema with append-only triggers.
  2. **5 High-Leverage Deterministic Verifiers (inside Docker read-only proxy sandbox):**
     - `evm_proxy_admin_audit.py` (ERC-1967 / Safe threshold / timelock delay / verified source diff)
     - `protocol_economics_audit.py` (free DefiLlama fees/yields/TVL + direct on-chain vesting/escrow contract unlock ratios, avoiding $300/mo unlock API paywalls in MVP)
     - `github_substantive_velocity.py` (core contract commits vs. docs/bot churn)
     - `tradoor_microstructure_adapter.py` (strictly decoupled, read-only client for `/api/catalog`, `/api/open-interest`, `/api/flow`, `/api/index/candles`, `/api/signals` + deep-link generator, pinned to versioned HTTP contracts with zero dependency on Tradoor's rapidly migrating internal Postgres schema, and graceful direct-exchange fallback)
     - `narrative_claim_extractor.py` (quarantined zero-tool LLM extractor over docs + governance proposals)
  3. **Gate D Citation Linter + Single-Pass Forensic Discrepancy & Thesis CLI:** `crux audit <slug>` -> freezes receipts -> runs Truth-vs-Narrative diff -> drafts `ThesisContract` -> commits to Git + SQLite.
  4. **Daily Deterministic Oracle Resolver:** Evaluates `oracle_expr` and computes live Brier/BSS scorecard.
- **MVP Exit Criteria:**
  - `100%` of numeric figures in generated dossiers/theses pass Citation Linter (`0` uncited numbers).
  - Run across 15 live crypto protocols; manually verify `>= 90%` precision on surfaced truth-vs-narrative discrepancies.
  - At least 20 live falsifiable predictions committed to the immutable ledger with automated daily resolution running.
- **Est. Monthly Cost (MVP):** `$25–$60/mo` (free/low-tier RPC + DefiLlama + self-hosted Tradoor + frontier LLM API for on-demand audits).

#### Phase 2 — V1 (Weeks 5–10): "Event-Driven Living OS & Blind Red/Blue Crux Court"
*Goal: Turn Crux from an on-demand CLI into an autonomous 24/7 Living Research OS with adversarial rigor.*

- **Build:**
  1. **Tier-0 Event Bus & Materiality Router (`crux-daemon`):** Watches on-chain proxy/timelock/treasury transfers, Snapshot/Tally governance proposals, unlock clocks, GitHub releases, and Tradoor SSE (`/api/liquidations/{ticker}/live`) + OI/flow regime shifts with 15-minute coalescing and daily budget cap.
  2. **Surgical Wiki Patcher & Delta Brief Bot (Telegram / Discord / TUI):** Emits ≤120-word delta alerts with clickable Tradoor chart deep-links (`?market=...&tf=...`).
  3. **Blind Red/Blue/Quant Crux Court:** Parallel isolated Blue + Forensic-Bear + Python Quant Simulator -> Non-LLM Citation Linter -> Cross-Model Evidence-Gated Judge outputting `CruxVerdict` + `ThesisContract`.
  4. **Tradoor Write-Bridge (subject to `tradoor-analyst` verification):** Push thesis invalidation levels to `/api/alerts`, optional setup zones to `/api/drawings`, and thesis tracking trades to `/api/journal`.
- **V1 Exit Criteria:**
  - Tracks 50 protocols continuously with `> 97%` of raw events filtered deterministically (`$0` LLM).
  - `< 5` Delta Briefs/day average in normal regimes; `< 10 min` latency on on-chain admin/upgrade events.
  - First 50+ resolved predictions evaluated on rolling BSS and ECE; Crux Court runs in `< 3 min` and `< $1.20/case`.
- **Est. Monthly Cost (V1):** `$80–$220/mo` (single 4 vCPU / 8 GB VPS running `crux-daemon` + optional `tradoor-server`, modest RPC/indexer tier, LLM API).

#### Phase 3 — V2 (Weeks 11–18): "The Self-Improving Epistemic Ratchet & Frost Script Quant Loop"
*Goal: Compounding autonomous improvement and deep quantitative/microstructure strategy verification.*

- **Build:**
  1. **Automated Playbook Ratchet (`crux ratchet`):** Weekly meta-postmortem over resolved theses stratified by macro regime (`BTC.D`, `TOTAL3`, volatility) + Kish effective sample size check -> opens Git PRs refining `playbooks/*.md` and materiality weights, gated by held-out BSS improvement.
  2. **Headless Frost Script Generator & Validator:** Quant Simulator compiles market-structure/order-flow hypotheses into sandboxed Frost Script strategies and replays them across Tradoor's archived 1m/4h partitions (with realistic exchange fees, slippage, funding, and Monte Carlo checks) — or runs equivalent Python/Rust partition replay if Frost Script CLI is unavailable.
  3. **Prediction-Market Calibration Benchmark:** Automatically anchors `p_baseline` against live Polymarket / Deribit options-implied probabilities wherever overlapping markets exist, measuring true alpha over crowd wisdom.
  4. **Cross-Protocol Contagion Graph:** Lightweight DuckDB recursive queries over `registry.yaml` dependencies (shared collateral, shared oracles, shared multisig signers, shared LST/bridge exposure) so a single exploit/upgrade event ripples alerts across every exposed thesis in seconds.
- **V2 Exit Criteria:**
  - Rolling 90d `BSS > +0.08` and `ECE < 0.05` across `N_eff >= 40` independent resolved theses.
  - Measurable BSS improvement from at least two ratified playbook ratchet iterations on out-of-sample theses.
  - Full contagion blast-radius query executes in `< 2 sec` deterministically.
- **Est. Monthly Cost (V2):** `$150–$400/mo` (adding richer SQL/indexer credits, higher RPC limits, and cross-model ensemble judging).

---

### 5.7 Tradoor Integration Assumptions Requiring Confirmation from `tradoor-analyst`

Our design treats Tradoor as a **decoupled companion sidecar** precisely so **zero core Crux capabilities break** if any Tradoor assumption fails. The following six integration points require explicit confirmation from `tradoor-analyst`'s codebase audit (`01-tradoor-and-open-bases.md`):

| # | Tradoor Integration Assumption | Why It Matters Architecturally | Clean Fallback If False |
|---|---|---|---|
| **A1** | **Headless / Service Authentication for Write APIs:** Whether self-hosted `tradoor-server` supports programmatic auth (or seeded `account_session` / `TRADOOR_ADMIN_KEY`) for `POST /api/alerts`, `/api/drawings`, `/api/journal`, and `/api/training/*`, and what rate limits `bins/server/src/limits.rs` enforces on internal/localhost requests. | Determines whether Crux can automatically push invalidation alerts, chart boxes, and paper-trade journals into the user's Tradoor workspace. | Keep Tradoor **read-only + URL deep-links** (`?market=...&tf=...`); deliver alerts via Crux's own Telegram bot and track journal/PnL natively inside `crux.db`. |
| **A2** | **Programmatic Reading of `/data` Columnar Partitions:** Exact binary format in `docs/format.md` / `crates/codec` — whether Python/DuckDB can decode the ~16-byte/min partition files directly or via a small wrapper binary over `crates/codec`. | Unlocks blisteringly fast local multi-year OHLCV history (5 yrs BTC 1m in 42 MB) for Quant Simulator backtests and `oracle_expr` resolution with zero exchange rate-limit pain. | Query exchange REST klines directly (cached into local Parquet files by `crux-core`) or expose a tiny read-only localhost endpoint. |
| **A3** | **Headless Frost Script Backtest Execution (V2):** Whether `crates/frost-script` + `crates/trade` can execute strategy backtests headlessly from CLI/Rust against local `/data` partitions, or if strategy backtesting is tightly coupled to the browser WASM worker (`web/`). | Determines whether Quant Simulator in V2 can auto-run Frost Script backtests directly inside the autonomous loop vs. only generating scripts for human paste-in. | Run deterministic Python/Polars/Rust backtests in `crux-core` sandbox and optionally export Frost Script snippets as human-viewable chart overlays. |
| **A4** | **Server-Side Funding Rate, Basis & L2 Depth Availability:** Our brief orientation verified server endpoints for candles, OI (`/api/open-interest`), liquidations SSE, net taker flow (`/api/flow`), and footprints — whereas DOM/orderbook appeared browser-direct via exchange WebSockets. Confirm whether `tradoor-server` exposes funding rates, perp-spot basis, or orderbook snapshots via API. | Funding rates and perp-spot basis are essential regime inputs for `ThesisContract` and crowded-long forensic checks. | Pull funding/basis/L2 depth directly from exchange public REST APIs (Hyperliquid, Binance, Bybit, OKX, Deribit) inside `crux-core`'s collector adapter. |
| **A5** | **Self-Hosted Scalability of Flow & Footprint Coin Caps:** README/architecture noted server-side footprint is limited to BTC/ETH (8 markets) and server-side net taker flow is capped at 20 coins total (7 per signed-in user). Confirm whether these are hardcoded constants or configurable for a self-hosted 50-token research watchlist, and their RAM/bandwidth cost. | Determines if Tradoor can serve as Crux's unified net-taker-flow feed across a 50-protocol watchlist or only for majors + top ~18 active thesis names. | Use Tradoor for BTC/ETH + top 15–18 active thesis coins (dynamically rotating tracked list via `/api/flow/coins/{coin}`), and use exchange candle taker-buy-volume / aggregator APIs for the remaining long tail. |
| **A6** | **AGPL-3.0 Boundary & Deployment Cleanliness:** Confirm exact license obligations if running an unmodified `tradoor-server` container on a private loopback network beside a closed/MIT-licensed `crux-core` communicating strictly over HTTP/SSE/CLI. | Protects optionality if the user ever opens Crux as a hosted service or commercial desk tool without forcing AGPL disclosure of proprietary playbooks/scoring logic. | Keep strict process & network boundary (zero linking against Tradoor crates; unmodified upstream Tradoor container). If full MIT/Apache stack is mandatory, swap the Tradoor adapter for direct exchange/CoinGlass/Hyperliquid collectors. |

---

## 6. Summary Decision Checklist

- **Do NOT build:** A generic LLM + RAG chatbot, a multi-turn Bull/Bear agent chatroom, or a monolithic fork of Tradoor.
- **DO build:** **Crux** — a lean, 4-object autonomous research architecture (**Evidence Receipts -> Bi-Temporal Protocol Wiki -> Triggered Blind Red/Blue Crux Audit -> Hash-Locked Brier Calibration Ratchet**) running on Git + SQLite/DuckDB + a read-only sandboxed Python collector.
- **How to use Tradoor:** Treat `tradoor-terminal/tradoor` as an **optional, decoupled Market-Microstructure & Visual-Validation Sidecar** behind a clean `MicrostructureAdapter` interface — leveraging its extraordinary Rust/WASM order-flow, OI, liquidation, index, and charting capabilities while keeping Crux's research engine self-contained, testable, and license-clean.
